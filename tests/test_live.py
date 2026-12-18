import io
import struct
import threading
import wave

import av
import numpy as np

from lecvyn import live
from lecvyn.live import LiveAudioFileStreamer, LiveTranscriber


def _pcm(value: int, duration_seconds: float) -> bytes:
    sample_count = int(16_000 * duration_seconds)
    return struct.pack("<h", value) * sample_count


def _wav(pcm: bytes, sample_rate: int = 16_000, channels: int = 1) -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as audio_file:
        audio_file.setnchannels(channels)
        audio_file.setsampwidth(2)
        audio_file.setframerate(sample_rate)
        audio_file.writeframes(pcm)
    return output.getvalue()


def test_wav_bytes_convert_to_mono_16khz_pcm():
    stereo_8khz = np.tile(np.array([1000, 3000], dtype="<i2"), 800).tobytes()

    converted = live.wav_bytes_to_pcm16_mono(_wav(stereo_8khz, sample_rate=8_000, channels=2))

    assert len(converted) == 1_600 * 2
    assert set(struct.unpack("<1600h", converted)) == {2000}


def test_submit_audio_segment_adds_pause_for_live_vad():
    class FakeTranscriber:
        def __init__(self):
            self.pcm = []

        def submit_pcm(self, data):
            self.pcm.append(data)
            return True

    transcriber = FakeTranscriber()
    live.submit_audio_segment(transcriber, _wav(_pcm(1000, 0.1)))

    assert len(transcriber.pcm) == 21
    assert sum(map(len, transcriber.pcm)) == (0.1 + 2.0) * 16_000 * 2
    assert transcriber.pcm[-1] == b"\x00\x00" * 1_600


def test_live_audio_file_streamer_feeds_pcm_without_auto_stopping_session(monkeypatch):
    class FakeProcess:
        def __init__(self, *_args, **_kwargs):
            self.stdout = io.BytesIO(_pcm(1000, 0.25))
            self.stderr = io.BytesIO()
            self.returncode = 0

        def poll(self):
            return self.returncode

        def wait(self):
            return self.returncode

        def terminate(self):
            self.returncode = -1

    class FakeTranscriber:
        def __init__(self):
            self.pcm = []
            self.stopped = False

        def submit_pcm(self, data):
            self.pcm.append(data)
            return True

        def stop(self):
            self.stopped = True

    monkeypatch.setattr("lecvyn.audio_utils.ffmpeg_exe", lambda: "ffmpeg")
    monkeypatch.setattr(live.subprocess, "Popen", FakeProcess)
    transcriber = FakeTranscriber()
    streamer = LiveAudioFileStreamer(
        b"uploaded audio",
        ".wav",
        transcriber,
        speed=1000,
    )
    temp_path = streamer._path

    assert streamer.wait(timeout=5)
    assert streamer.snapshot()["error"] is None
    assert streamer.snapshot()["progress_seconds"] == 0.25
    assert b"".join(transcriber.pcm) == _pcm(1000, 0.25)
    assert not transcriber.stopped
    transcriber.stop()
    assert transcriber.stopped
    assert not temp_path.exists()


def test_live_transcriber_batches_audio_and_offsets_timestamps():
    calls = []

    def fake_transcribe(path, language):
        with wave.open(path, "rb") as audio_file:
            assert audio_file.getframerate() == 16_000
            assert audio_file.getnchannels() == 1
            assert audio_file.getnframes() == 16_000
        calls.append(language)
        return [{"start": 0.2, "end": 0.8, "text": "TCP is reliable"}]

    transcriber = LiveTranscriber("en", "TCP vs UDP", batch_seconds=1, transcribe_fn=fake_transcribe)
    assert transcriber.submit_pcm(_pcm(1000, 1))
    transcriber.stop()
    assert transcriber.wait(timeout=5)

    snapshot = transcriber.snapshot()
    assert calls == ["en"]
    assert snapshot["segments"] == [
        {"start": 0.2, "end": 0.8, "text": "TCP is reliable"}
    ]
    assert snapshot["chunks"][0]["text"] == "TCP is reliable"
    assert snapshot["transcribed_seconds"] == 1
    assert snapshot["error"] is None


def test_live_transcriber_surfaces_transcription_failure():
    def failed_transcribe(_path, _language):
        raise RuntimeError("ASR unavailable")

    transcriber = LiveTranscriber(None, "Networks", batch_seconds=1, transcribe_fn=failed_transcribe)
    transcriber.submit_pcm(_pcm(1000, 1))
    transcriber.stop()
    assert transcriber.wait(timeout=5)

    assert "ASR unavailable" in transcriber.snapshot()["error"]


def test_audio_frame_callback_resamples_browser_audio():
    audio_shapes = []

    def fake_transcribe(path, _language):
        with wave.open(path, "rb") as audio_file:
            audio_shapes.append(
                (
                    audio_file.getframerate(),
                    audio_file.getnchannels(),
                    audio_file.getnframes(),
                )
            )
        return []

    input_frame = av.AudioFrame(format="s16", layout="stereo", samples=480)
    input_frame.sample_rate = 48_000
    for plane in input_frame.planes:
        plane.update(struct.pack("<h", 1000) * (plane.buffer_size // 2))

    transcriber = LiveTranscriber(None, "Networks", batch_seconds=1, transcribe_fn=fake_transcribe)
    for _ in range(100):
        assert transcriber.audio_frame_callback(input_frame) is input_frame
    transcriber.stop()
    assert transcriber.wait(timeout=5)

    assert audio_shapes
    assert audio_shapes[0][0:2] == (16_000, 1)
    assert 15_000 <= audio_shapes[0][2] <= 16_000


def test_live_transcriber_keeps_pause_audio_in_30_second_batch():
    transcribed = threading.Event()
    batch_frames = []

    def fake_transcribe(path, _language):
        with wave.open(path, "rb") as audio_file:
            batch_frames.append(audio_file.getnframes())
        transcribed.set()
        return [{"start": 0.0, "end": 0.1, "text": "Topic explained"}]

    transcriber = LiveTranscriber(
        "en",
        "Networks",
        batch_seconds=30,
        transcribe_fn=fake_transcribe,
    )
    transcriber.submit_pcm(_pcm(1000, 4))
    transcriber.submit_pcm(_pcm(0, 1.5))

    assert not transcribed.wait(timeout=0.1)
    transcriber.submit_pcm(_pcm(1000, 24.5))
    assert transcribed.wait(timeout=5)
    transcriber.stop()
    assert transcriber.wait(timeout=5)
    assert batch_frames == [30 * 16_000]
    assert transcriber.snapshot()["chunks"][0]["text"] == "Topic explained"


def test_live_transcriber_flushes_default_30_second_batch():
    transcribed = threading.Event()
    batch_frames = []

    def fake_transcribe(path, _language):
        with wave.open(path, "rb") as audio_file:
            batch_frames.append(audio_file.getnframes())
        transcribed.set()
        return [{"start": 0.0, "end": 30.0, "text": "Teacher explanation"}]

    transcriber = LiveTranscriber(
        "en",
        "Networks",
        transcribe_fn=fake_transcribe,
    )
    transcriber.submit_pcm(_pcm(1000, 30))

    assert transcribed.wait(timeout=5)
    transcriber.stop()
    assert transcriber.wait(timeout=5)
    assert batch_frames == [30 * 16_000]
    assert transcriber.snapshot()["chunks"][0]["text"] == "Teacher explanation"


def test_live_transcriber_flushes_at_configured_interval_without_a_pause():
    transcribed = threading.Event()

    def fake_transcribe(_path, _language):
        transcribed.set()
        return [{"start": 0.0, "end": 20.0, "text": "Continuous lecture"}]

    transcriber = LiveTranscriber("en", "Networks", transcribe_fn=fake_transcribe)
    transcriber.submit_pcm(_pcm(1000, 30))

    assert transcribed.wait(timeout=5)
    transcriber.stop()
    assert transcriber.wait(timeout=5)
    assert transcriber.snapshot()["chunks"][0]["text"] == "Continuous lecture"


def test_live_transcriber_flushes_after_active_speech_limit():
    transcribed = threading.Event()

    def fake_transcribe(_path, _language):
        transcribed.set()
        return [{"start": 0.0, "end": 0.5, "text": "Continuous speech"}]

    transcriber = LiveTranscriber(
        "en",
        "Networks",
        batch_seconds=0.5,
        transcribe_fn=fake_transcribe,
    )
    transcriber.submit_pcm(_pcm(1000, 0.6))

    assert transcribed.wait(timeout=5)
    transcriber.stop()
    assert transcriber.wait(timeout=5)
    assert transcriber.snapshot()["chunks"][0]["text"] == "Continuous speech"


def test_capture_queues_next_batch_while_previous_asr_is_running():
    asr_started = threading.Event()
    release_asr = threading.Event()
    calls = []

    def slow_transcribe(_path, _language):
        calls.append(len(calls))
        if len(calls) == 1:
            asr_started.set()
            assert release_asr.wait(timeout=5)
        return [{"start": 0.0, "end": 0.6, "text": f"Batch {len(calls)}"}]

    transcriber = LiveTranscriber(
        "en",
        "Networks",
        batch_seconds=0.5,
        transcribe_fn=slow_transcribe,
    )
    try:
        transcriber.submit_pcm(_pcm(1000, 0.6))
        assert asr_started.wait(timeout=5)
        transcriber.submit_pcm(_pcm(1000, 0.6))
        for _ in range(50):
            if transcriber.snapshot()["queued_batches"]:
                break
            threading.Event().wait(0.01)
        assert transcriber.snapshot()["queued_batches"] == 1
    finally:
        release_asr.set()
        transcriber.stop()

    assert transcriber.wait(timeout=5)
    assert [chunk["text"] for chunk in transcriber.snapshot()["chunks"]] == [
        "Batch 1",
        "Batch 2",
    ]
