import requests

from lecvyn import llm, videos


def test_fallback_queries_are_topic_specific():
    queries = videos.fallback_queries("  TCP   vs UDP ", "Computer Networks")

    assert queries == [
        "TCP vs UDP Computer Networks lecture",
        "TCP vs UDP explained with examples",
        "Computer Networks TCP vs UDP tutorial",
    ]


def test_recommend_uses_search_links_when_groq_is_unavailable(monkeypatch):
    monkeypatch.setattr(videos.config, "YOUTUBE_API_KEY", "")

    def fail_video_queries(_text, **_kwargs):
        raise llm.GroqConnectionError("Cannot connect to Groq")

    monkeypatch.setattr(llm, "video_queries", fail_video_queries)
    suggestions, warnings = videos.recommend(
        "sample transcript", "TCP vs UDP", "Computer Networks"
    )

    assert suggestions
    assert all(item["kind"] == "search" for item in suggestions)
    assert any("Groq is unavailable" in warning for warning in warnings)
    assert any("YouTube API key is not set" in warning for warning in warnings)


def test_video_ranking_filters_irrelevant_results():
    def embed(texts):
        return [
            [1.0, 0.0] if "tcp" in text.lower() or "reliable transport" in text.lower()
            else [0.0, 1.0]
            for text in texts
        ]

    ranked = videos._rank_videos(
        [
            {"title": "TCP reliable transport explained", "description": ""},
            {"title": "Unrelated cooking tutorial", "description": ""},
        ],
        "TCP vs UDP",
        "TCP is reliable transport.",
        embed,
    )

    assert [video["title"] for video in ranked] == ["TCP reliable transport explained"]


def test_youtube_api_connection_failure_returns_links_with_warning(monkeypatch):
    monkeypatch.setattr(videos.config, "YOUTUBE_API_KEY", "test-key")

    def fail_api(_query, _count):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(videos, "_api", fail_api)
    suggestions, warning = videos.suggest_with_status(["TCP vs UDP"])

    assert suggestions[0]["kind"] == "search"
    assert "could not be reached" in warning
