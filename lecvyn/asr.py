"""Step 1: Speech to text. Returns a list of segments: {"start", "end", "text"}."""
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from . import audio_utils, config

SEGMENT_SECONDS = 600
PARALLEL = 3
ASR_MODEL = getattr(config, "ASR_MODEL", None) or os.getenv("ASR_MODEL", "whisper-large-v3-turbo")
LOCAL_ASR_MODEL = getattr(config, "LOCAL_ASR_MODEL", None) or os.getenv("LOCAL_ASR_MODEL", "Dafisns/whisper-turbo-multilingual-cf-ct2")


def transcribe(audio_path: str, language: str | None = None, progress=None) -> list[dict]:
    """language: None = auto-detect, or "en", "hi", "kn"."""
    backend = config.ASR_BACKEND
    if backend == "local":
        return _local(audio_path, language)
    if backend == "local-multi":
        return _local_multilingual(audio_path, language)
    return _groq(audio_path, language, progress)


def _groq_one(part_path: str, language: str | None) -> list[dict]:
    """One small file -> segments. Retries on network errors and rate limits."""
    from groq import (
        APIConnectionError,
        APIStatusError,
        AuthenticationError,
        Groq,
        RateLimitError,
    )

    client = Groq(api_key=config.GROQ_API_KEY, timeout=30, max_retries=0)
    last = None
    for wait in (0, 3, 8, 20, 40):
        if wait:
            time.sleep(wait)
        try:
            with open(part_path, "rb") as f:
                kwargs = dict(file=(os.path.basename(part_path), f.read()), model=ASR_MODEL,
                              response_format="verbose_json", timestamp_granularities=["segment"])
            if language:
                kwargs["language"] = language
            res = client.audio.transcriptions.create(**kwargs)
            segs = res.segments if hasattr(res, "segments") else res["segments"]
            out = []
            for s in segs:
                g = (lambda k: s[k] if isinstance(s, dict) else getattr(s, k))
                out.append({"start": float(g("start")), "end": float(g("end")), "text": g("text").strip()})
            return out
        except AuthenticationError as e:
            raise RuntimeError(
                "Groq rejected the API key. Replace GROQ_API_KEY in the local .env file."
            ) from e
        except RateLimitError as e:
            last = e
        except APIConnectionError as e:
            last = e
        except APIStatusError as e:
            raise RuntimeError(
                f"Groq speech-to-text returned HTTP {e.status_code}. Check the model and API account."
            ) from e
        except Exception as e:
            raise RuntimeError(f"Groq speech-to-text request failed: {e}") from e
    if isinstance(last, APIConnectionError):
        raise RuntimeError(
            "Cannot connect to Groq speech recognition. Check internet access, firewall/proxy settings, and retry."
        ) from last
    if isinstance(last, RateLimitError):
        raise RuntimeError("Groq speech recognition rate limit reached. Wait briefly and try again.") from last
    raise RuntimeError(f"Groq speech-to-text failed after retries: {last}") from last


def _groq(audio_path, language, progress):
    with tempfile.TemporaryDirectory() as tmp:
        parts = audio_utils.prepare_audio(audio_path, tmp, SEGMENT_SECONDS)
        total = len(parts)
        if progress:
            progress(0, total, f"Audio prepared ({total} part{'s' if total > 1 else ''}), transcribing...")
        results = {}
        with ThreadPoolExecutor(max_workers=PARALLEL) as ex:
            futs = {ex.submit(_groq_one, p, language): i for i, p in enumerate(parts)}
            for n, fut in enumerate(as_completed(futs), 1):
                i = futs[fut]
                try:
                    results[i] = fut.result()
                except Exception as e:
                    raise RuntimeError(f"Part {i + 1} of {total} failed: {e}") from e
                if progress:
                    progress(n, total, f"Transcribed {n} of {total} parts")
    segs = []
    for i in range(total):
        off = i * SEGMENT_SECONDS
        for s in results[i]:
            segs.append({"start": s["start"] + off, "end": s["end"] + off, "text": s["text"]})
    return segs


_local_model = None
_local_multi_model = None


def _local(audio_path, language):
    global _local_model
    from faster_whisper import WhisperModel

    if _local_model is None:
        _local_model = WhisperModel(config.LOCAL_WHISPER_SIZE, device="cpu", compute_type="int8")
    segments, _ = _local_model.transcribe(audio_path, language=language, vad_filter=True)
    return [{"start": s.start, "end": s.end, "text": s.text.strip()} for s in segments]


def _local_multilingual(audio_path, language):
    """Multilingual ASR using CTranslate2 model with Kannada support."""
    global _local_multi_model
    from faster_whisper import WhisperModel

    if _local_multi_model is None:
        _local_multi_model = WhisperModel(LOCAL_ASR_MODEL, device="cpu", compute_type="int8")
    segments, _ = _local_multi_model.transcribe(audio_path, language=language, vad_filter=True)
    return [{"start": s.start, "end": s.end, "text": s.text.strip()} for s in segments]