"""YouTube video suggestions with relevance ranking."""
from urllib.parse import quote_plus
import requests
from . import config

MIN_VIDEO_RELEVANCE = 0.35


def _search_link(q):
    return {"title": f"Search YouTube: {q}", "url": "https://www.youtube.com/results?search_query=" + quote_plus(q),
            "thumb": None, "channel": None, "kind": "search", "relevance": 0.0, "why": ""}

def fallback_queries(topic: str, subject: str = "") -> list[str]:
    topic = " ".join(topic.split())
    subject = " ".join(subject.split())
    candidates = [
        f"{topic} {subject} lecture".strip(),
        f"{topic} explained with examples".strip(),
        f"{subject} {topic} tutorial".strip(),
    ]
    return list(dict.fromkeys(query for query in candidates if query))[:3]

def _api(q, n):
    r = requests.get("https://www.googleapis.com/youtube/v3/search", timeout=15, params={
        "part": "snippet", "q": q, "type": "video", "maxResults": n, "key": config.YOUTUBE_API_KEY,
        "safeSearch": "strict", "videoEmbeddable": "true"})
    r.raise_for_status()
    out = []
    for it in r.json().get("items", []):
        sn = it["snippet"]
        title = sn["title"]
        # Filter out Shorts / irrelevant entertainment
        if "#shorts" in title.lower() or "shorts" in sn.get("description", "").lower():
            continue
        out.append({"title": title, "url": "https://www.youtube.com/watch?v=" + it["id"]["videoId"],
                    "thumb": sn["thumbnails"].get("medium", {}).get("url"), "channel": sn.get("channelTitle"),
                    "kind": "video", "description": sn.get("description", "")})
    return out

def _cosine(a, b):
    import numpy as np
    a = np.array(a, dtype=float); b = np.array(b, dtype=float)
    denom = (np.linalg.norm(a) * np.linalg.norm(b)) + 1e-9
    return float(a @ b / denom)

def _rank_videos(videos_list, topic, text_summary, embed_fn):
    if not videos_list:
        return []
    ref_text = f"{topic}. {text_summary[:500]}"
    ref_vec = embed_fn([ref_text])[0]
    scored = []
    for v in videos_list:
        desc = v.get("description", "")
        title = v.get("title", "")
        vec = embed_fn([f"{title}. {desc[:300]}"])[0]
        score = _cosine(ref_vec, vec)
        if score < MIN_VIDEO_RELEVANCE:
            continue
        v["relevance"] = round(score, 3)
        v["why"] = f"Matches lecture topic '{topic}' (relevance {score:.2f})"
        scored.append((score, v))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [v for _, v in scored]

def suggest_with_status(queries: list[str], total: int = 5, topic: str = "", text_summary: str = "", embed_fn=None) -> tuple[list[dict], str | None]:
    if not queries:
        raise ValueError("At least one video search query is required")
    if not config.YOUTUBE_API_KEY:
        return (
            [_search_link(query) for query in queries[:total]],
            "YouTube API key is not set; showing YouTube search links instead.",
        )

    try:
        seen, results = set(), []
        for query in queries:
            for video in _api(query, 3):
                if video["url"] not in seen:
                    seen.add(video["url"])
                    results.append(video)
        if results:
            if embed_fn is not None:
                ranked = _rank_videos(results, topic, text_summary, embed_fn)
                if ranked:
                    return ranked[:total], None
                return (
                    [_search_link(query) for query in queries[:total]],
                    "YouTube results did not meet the topic-relevance threshold; showing focused search links instead.",
                )
            return results[:total], None
        return (
            [_search_link(query) for query in queries[:total]],
            "YouTube returned no matching videos; showing search links instead.",
        )
    except requests.RequestException as error:
        return (
            [_search_link(query) for query in queries[:total]],
            f"YouTube could not be reached ({type(error).__name__}); showing search links instead.",
        )

def suggest(queries: list[str], total: int = 5, **kwargs) -> list[dict]:
    return suggest_with_status(queries, total, **kwargs)[0]

def recommend(
    lecture_text: str,
    topic: str,
    subject: str = "",
    total: int = 5,
    regenerate: bool = False,
    variation_seed: int = 0,
) -> tuple[list[dict], list[str]]:
    from . import llm
    from .embedder import embed
    warnings = []
    try:
        queries = llm.video_queries(
            lecture_text, regenerate=regenerate, variation_seed=variation_seed
        )
    except llm.GroqRequestError as error:
        queries = fallback_queries(topic, subject)
        warnings.append(
            f"Groq is unavailable ({error}). Showing direct YouTube searches for this lecture."
        )
    suggestions, status = suggest_with_status(
        queries, total=total, topic=topic, text_summary=lecture_text, embed_fn=embed
    )
    if status:
        warnings.append(status)
    return suggestions, warnings