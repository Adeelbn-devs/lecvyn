"""Buffer live microphone audio and transcribe it in short batches."""
import io
import queue
import subprocess
import tempfile
import threading
import time
import wave
from pathlib import Path
from typing import Callable

import numpy as np

from . import asr

SAMPLE_RATE = 16_000
BYTES_PER_SECOND = SAMPLE_RATE * 2
_BATCH_STOP = object()


def wav_bytes_to_pcm16_mono(audio_data: bytes, sample_rate: int = SAMPLE_RATE) -> bytes:
    """Decode PCM WAV data and convert it to the live transcriber's audio format."""
    try:
        with wave.open(io.BytesIO(audio_data), "rb") as wav_file:
            channels = wav_file.getnchannels()
            source_rate = wav_file.getframerate()
            sample_width = wav_file.getsampwidth()
            frames = wav_file.readframes(wav_file.getnframes())
    except (wave.Error, EOFError) as error:
        raise ValueError(f"Could not read the recorded WAV audio: {error}") from error

    if not channels or not source_rate or sample_width not in (1, 2, 4):
        raise ValueError("The recorded audio must use PCM WAV with 1, 2, or 4-byte samples.")
    if sample_width == 1:
        samples = (np.frombuffer(frames, dtype=np.uint8).astype(np.int16) - 128) << 8
    elif sample_width == 2:
        samples = np.frombuffer(frames, dtype="<i2").copy()
    else:
        samples = (np.frombuffer(frames, dtype="<i4") >> 16).astype(np.int16)
    if not samples.size:
        raise ValueError("The recorded audio contains no samples.")

    samples = samples.reshape(-1, channels).astype(np.float32).mean(axis=1)
    if source_rate != sample_rate:
        target_count = max(1, round(len(samples) * sample_rate / source_rate))
        target_positions = np.arange(target_count) * source_rate / sample_rate
        samples = np.interp(target_positions, np.arange(len(samples)), samples)
    return np.clip(samples, -32768, 32767).astype("<i2").tobytes()


def submit_audio_segment(
    transcriber: "LiveTranscriber",
    audio_data: bytes,
    frame_seconds: float = 0.1,
) -> None:
    """Submit one browser recording and a pause marker to the live VAD pipeline."""
    pcm = wav_bytes_to_pcm16_mono(audio_data)
    frame_bytes = max(2, int(SAMPLE_RATE * 2 * frame_seconds))
    frame_bytes -= frame_bytes % 2
    for offset in range(0, len(pcm), frame_bytes):
        if not transcriber.submit_pcm(pcm[offset : offset + frame_bytes]):
            raise RuntimeError("The live transcription queue is full.")

    silence_bytes = b"\x00\x00" * SAMPLE_RATE * 2
    for offset in range(0, len(silence_bytes), frame_bytes):
        if not transcriber.submit_pcm(silence_bytes[offset : offset + frame_bytes]):
            raise RuntimeError("The live transcription queue is full.")


class LiveAudioFileStreamer:
    """Pace a local audio/video file into a live transcriber via FFmpeg PCM output."""

    def __init__(
        self,
        file_data: bytes,
        suffix: str,
        transcriber: "LiveTranscriber",
        speed: float = 4.0,
        frame_seconds: float = 0.25,
    ):
        if speed <= 0 or frame_seconds <= 0:
            raise ValueError("Playback speed and frame duration must be positive.")
        file_handle = tempfile.NamedTemporaryFile(suffix=suffix or ".media", delete=False)
        self._path = Path(file_handle.name)
        try:
            with file_handle:
                file_handle.write(file_data)
        except Exception:
            self._path.unlink(missing_ok=True)
            raise

        self._transcriber = transcriber
        self._speed = speed
        self._frame_bytes = max(2, int(SAMPLE_RATE * 2 * frame_seconds))
        self._stop = threading.Event()
        self._finished = threading.Event()
        self._lock = threading.Lock()
        self._process = None
        self._progress_seconds = 0.0
        self._error = None
        self._thread = threading.Thread(
            target=self._run,
            daemon=True,
            name="lecvyn-live-file-stream",
        )
        self._thread.start()

    def _run(self) -> None:
        process = None
        try:
            from .audio_utils import ffmpeg_exe

            process = subprocess.Popen(
                [
                    ffmpeg_exe(),
                    "-nostdin",
                    "-loglevel",
                    "error",
                    "-i",
                    str(self._path),
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    str(SAMPLE_RATE),
                    "-f",
                    "s16le",
                    "-acodec",
                    "pcm_s16le",
                    "pipe:1",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            with self._lock:
                self._process = process

            started = time.monotonic()
            while not self._stop.is_set():
                pcm = process.stdout.read(self._frame_bytes)
                if not pcm:
                    break
                if not self._transcriber.submit_pcm(pcm):
                    if not self._stop.is_set():
                        raise RuntimeError(
                            "The live transcription queue is full; the demo stream stopped."
                        )
                    break
                with self._lock:
                    self._progress_seconds += len(pcm) / BYTES_PER_SECOND
                    target_elapsed = self._progress_seconds / self._speed
                delay = target_elapsed - (time.monotonic() - started)
                if delay > 0 and self._stop.wait(delay):
                    break

            if self._stop.is_set() and process.poll() is None:
                process.terminate()
            return_code = process.wait()
            error_output = process.stderr.read().decode("utf-8", errors="replace").strip()
            if return_code and not self._stop.is_set():
                detail = error_output[-500:] or "FFmpeg could not decode the selected media."
                raise RuntimeError(detail)
        except Exception as error:
            with self._lock:
                self._error = str(error)
        finally:
            try:
                if process and process.poll() is None:
                    process.terminate()
                    process.wait()
                with self._lock:
                    self._process = None
                self._path.unlink(missing_ok=True)
            except Exception as error:
                with self._lock:
                    self._error = self._error or f"Could not clean up demo stream: {error}"
            finally:
                self._finished.set()

    def stop(self) -> None:
        self._stop.set()
        with self._lock:
            process = self._process
        if process and process.poll() is None:
            process.terminate()

    def wait(self, timeout: float | None = None) -> bool:
        self._thread.join(timeout)
        return self._finished.is_set()

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "progress_seconds": self._progress_seconds,
                "error": self._error,
                "running": not self._finished.is_set(),
                "finished": self._finished.is_set(),
            }


class LiveTranscriber:
    def __init__(
        self,
        language: str | None,
        topic: str,
        batch_seconds: float = 30,
        silence_threshold: float = 500,
        transcribe_fn: Callable | None = None,
    ):
        self.language = language
        self.topic = topic
        self.batch_seconds = batch_seconds
        self.silence_threshold = silence_threshold
        self._transcribe = transcribe_fn or asr.transcribe
        self._incoming: queue.Queue[bytes] = queue.Queue()
        self._batches: queue.Queue[object] = queue.Queue()
        self._lock = threading.Lock()
        self._closing = threading.Event()
        self._capture_finished = threading.Event()
        self._finished = threading.Event()
        self._resampler = None
        self._segments = []
        self._chunks = []
        self._error = None
        self._received_bytes = 0
        self._processed_seconds = 0.0
        self._last_latency_ms = None
        self._transcription_thread = threading.Thread(
            target=self._transcribe_queued_batches,
            daemon=True,
            name="lecvyn-live-asr-worker",
        )
        self._thread = threading.Thread(
            target=self._run,
            daemon=True,
            name="lecvyn-live-audio-buffer",
        )
        self._transcription_thread.start()
        self._thread.start()

    def audio_frame_callback(self, frame):
        if self._closing.is_set():
            return frame
        try:
            if self._resampler is None:
                from av import AudioResampler

                self._resampler = AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
            output_frames = self._resampler.resample(frame)
            if output_frames is None:
                return frame
            for output_frame in output_frames:
                self.submit_pcm(output_frame.to_ndarray().tobytes())
        except Exception as error:
            with self._lock:
                self._error = f"Could not decode microphone audio: {error}"
            self.stop()
        return frame

    def submit_pcm(self, pcm: bytes) -> bool:
        if not pcm:
            return False
        with self._lock:
            if self._closing.is_set():
                return False
            self._incoming.put(pcm)
            self._received_bytes += len(pcm)
        return True

    def _transcribe_batch(self, pcm: bytes, start_seconds: float) -> None:
        duration = len(pcm) / BYTES_PER_SECOND
        if not pcm:
            return
        started = time.monotonic()
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as audio_file:
                temp_path = Path(audio_file.name)
            with wave.open(str(temp_path), "wb") as audio_file:
                audio_file.setnchannels(1)
                audio_file.setsampwidth(2)
                audio_file.setframerate(SAMPLE_RATE)
                audio_file.writeframes(pcm)
            segments = self._transcribe(str(temp_path), self.language)
            batch_text = " ".join(segment["text"].strip() for segment in segments if segment["text"].strip())
            with self._lock:
                for segment in segments:
                    text = segment["text"].strip()
                    if text:
                        self._segments.append(
                            {
                                "start": start_seconds + float(segment["start"]),
                                "end": start_seconds + float(segment["end"]),
                                "text": text,
                            }
                        )
                if batch_text:
                    self._chunks.append(
                        {
                            "id": len(self._chunks),
                            "start": start_seconds,
                            "end": start_seconds + duration,
                            "text": batch_text,
                        }
                    )
                self._processed_seconds += duration
                self._last_latency_ms = (time.monotonic() - started) * 1000
        finally:
            if temp_path and temp_path.exists():
                temp_path.unlink()

    def _contains_speech(self, pcm: bytes) -> bool:
        samples = np.frombuffer(pcm, dtype=np.int16)
        if not samples.size:
            return False
        rms = float(np.sqrt(np.mean(samples.astype(np.float32) ** 2)))
        return rms >= self.silence_threshold

    def _transcribe_queued_batches(self) -> None:
        try:
            while True:
                batch = self._batches.get()
                if batch is _BATCH_STOP:
                    break
                pcm, start_seconds = batch
                try:
                    self._transcribe_batch(pcm, start_seconds)
                except Exception as error:
                    with self._lock:
                        self._error = f"Live transcription batch failed: {error}"
        finally:
            self._finished.set()

    def _run(self) -> None:
        buffer = bytearray()
        buffer_start = 0.0
        active_seconds = 0.0
        audio_clock = 0.0
        try:
            while True:
                try:
                    pcm = self._incoming.get(timeout=0.25)
                except queue.Empty:
                    if self._closing.is_set():
                        break
                    continue

                duration = len(pcm) / BYTES_PER_SECOND
                speech = self._contains_speech(pcm)
                if not buffer:
                    buffer_start = audio_clock
                buffer.extend(pcm)
                if speech:
                    active_seconds += duration
                audio_clock += duration
                if audio_clock - buffer_start >= self.batch_seconds:
                    if active_seconds:
                        self._batches.put((bytes(buffer), buffer_start))
                    buffer = bytearray()
                    active_seconds = 0.0
                    buffer_start = audio_clock

            if buffer and active_seconds:
                self._batches.put((bytes(buffer), buffer_start))
        except Exception as error:
            with self._lock:
                self._error = f"Live audio capture failed: {error}"
            self.stop()
        finally:
            self._capture_finished.set()
            self._batches.put(_BATCH_STOP)

    def stop(self) -> None:
        with self._lock:
            self._closing.set()

    def wait(self, timeout: float | None = None) -> bool:
        started = time.monotonic()
        self._thread.join(timeout)
        if timeout is None:
            remaining = None
        else:
            remaining = max(0.0, timeout - (time.monotonic() - started))
        self._transcription_thread.join(remaining)
        return self._finished.is_set()

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "segments": list(self._segments),
                "chunks": [dict(chunk) for chunk in self._chunks],
                "error": self._error,
                "captured_seconds": self._received_bytes / BYTES_PER_SECOND,
                "transcribed_seconds": self._processed_seconds,
                "queued_frames": self._incoming.qsize(),
                "queued_batches": self._batches.qsize(),
                "last_latency_ms": self._last_latency_ms,
                "capture_finished": self._capture_finished.is_set(),
                "finished": self._finished.is_set(),
            }
