"""Step 3: Off-topic filter using multilingual embeddings + cosine similarity + TextTiling + LLM verify."""
import numpy as np
import re
from . import config


def _texttiling_boundaries(vecs: np.ndarray, window_size: int = 3, num_boundaries: int = 5) -> list[int]:
    """Simple TextTiling-inspired boundary detection."""
    if len(vecs) < window_size * 2:
        return []

    boundaries = []

    for i in range(window_size, len(vecs) - window_size):
        before = vecs[i - window_size:i].mean(axis=0)
        after = vecs[i:i + window_size].mean(axis=0)
        before = before / (np.linalg.norm(before) + 1e-9)
        after = after / (np.linalg.norm(after) + 1e-9)
        sim = float(before @ after)
        boundaries.append((i, sim))

    boundaries.sort(key=lambda x: x[1])
    return [b[0] for b in boundaries[:num_boundaries]]


def _llm_verify_chunk(text: str, topic: str) -> bool:
    """Use LLM to verify if a chunk is on-topic (for borderline cases)."""
    if not config.GROQ_API_KEY:
        return True

    from groq import Groq
    client = Groq(api_key=config.GROQ_API_KEY)

    prompt = f"""Does the following text belong to a lecture about "{topic}"?
Answer ONLY "yes" or "no".

Text:
{text[:1000]}"""

    try:
        resp = client.chat.completions.create(
            model=config.LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=10,
        )
        answer = resp.choices[0].message.content.strip().lower()
        return "yes" in answer
    except Exception:
        return True


def filter_chunks(chunks, embed_fn, topic: str = "", threshold: float = 0.25, verify_borderline: bool = False):
    """Adds 'score', 'on_topic', and 'boundary' to every chunk."""
    if not chunks:
        return chunks

    texts = [c["text"] for c in chunks]
    vecs = embed_fn(texts)

    if topic.strip():
        ref = embed_fn([topic])[0]
    else:
        ref = vecs.mean(axis=0)
        ref = ref / (np.linalg.norm(ref) + 1e-9)

    scores = vecs @ ref

    # Adaptive threshold: if all scores are low but close together, use relative threshold
    effective_threshold = threshold
    if len(scores) >= 3 and topic.strip():
        sorted_scores = sorted(scores)
        if sorted_scores[-1] < threshold:
            effective_threshold = sorted_scores[int(len(sorted_scores) * 0.6)]
            effective_threshold = max(effective_threshold, 0.1)

    boundaries = _texttiling_boundaries(vecs)

    for i, (c, v, s) in enumerate(zip(chunks, vecs, scores)):
        c["vec"] = v
        c["score"] = float(s)
        c["boundary"] = bool(i in boundaries)

        on_topic = bool(s >= effective_threshold)

        if verify_borderline and abs(s - threshold) < 0.1 and topic.strip():
            on_topic = _llm_verify_chunk(c["text"], topic)

        c["on_topic"] = on_topic

    return chunks