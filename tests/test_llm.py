import json
from types import SimpleNamespace

import httpx
import pytest
import requests

from groq import APIConnectionError, RateLimitError

from lecvyn import llm
from lecvyn.llm import _json, _normalise_quiz


def test_json_parses_fenced_json_with_surrounding_text():
    assert _json('Result:\n```json\n[{"front": "A", "back": "B"}]\n```') == [
        {"front": "A", "back": "B"}
    ]


def test_json_rejects_unparseable_output():
    with pytest.raises(ValueError, match="valid JSON"):
        _json("No structured result")


def test_analyze_syllabus_coverage_returns_structured_results(monkeypatch):
    response = {
        "covered_topics": ["Reliable delivery"],
        "missed_or_pending_topics": ["Flow control"],
        "important_pyq_matches": ["Explain TCP acknowledgements."],
        "missing_context_alert": "The lecture did not explain flow control.",
    }
    captured = {}

    def fake_chat(system, user, temperature):
        captured.update(system=system, user=user, temperature=temperature)
        return json.dumps(response)

    monkeypatch.setattr(llm, "_chat", fake_chat)

    result = llm.analyze_syllabus_coverage(
        "TCP uses acknowledgements.",
        ["Unit 1 syllabus: reliable delivery and flow control"],
        ["Explain TCP acknowledgements."],
    )

    assert result == response
    assert "LECTURE TRANSCRIPT" in captured["user"]
    assert "UPLOADED SYLLABUS" in captured["user"]
    assert "UPLOADED PREVIOUS QUESTION PAPERS" in captured["user"]


def test_make_live_note_section_returns_fast_grounded_bullets(monkeypatch):
    captured = {}

    def fake_chat(system, user, temperature):
        captured.update(system=system, user=user, temperature=temperature)
        return "- TCP acknowledges received data.\n- Missing data is retransmitted."

    monkeypatch.setattr(llm, "_live_chat", fake_chat)

    result = llm.make_live_note_section(
        "TCP acknowledges received data.",
        "TCP reliability",
        existing_diagram="flowchart LR\nA[\"TCP\"]",
        syllabus_text="Unit 2: Reliable delivery",
        existing_transcript="TCP retransmits missing data.",
    )

    assert result == {
        "note_section": "- TCP acknowledges received data.\n- Missing data is retransmitted.",
        "flowchart": 'flowchart LR\nA["TCP"]',
        "syllabus_topics": [],
        "covered_syllabus_topics": [],
    }
    assert "only facts in the newly spoken teacher segment" in captured["system"]
    assert "Unit 2: Reliable delivery" in captured["user"]
    assert "TCP retransmits missing data." not in captured["user"]


def test_make_live_note_section_accepts_one_fact_from_a_short_segment(monkeypatch):
    monkeypatch.setattr(llm, "_live_chat", lambda *_args, **_kwargs: "- TCP uses acknowledgements.")

    result = llm.make_live_note_section("TCP uses acknowledgements.", "TCP reliability")

    assert result["note_section"] == "- TCP uses acknowledgements."


@pytest.mark.parametrize("language", ["Hindi", "Kannada"])
def test_make_live_note_section_requests_selected_language(monkeypatch, language):
    captured = {}

    def fake_live_chat(system, user, temperature):
        captured.update(system=system, user=user, temperature=temperature)
        return "- TCP delivers data reliably."

    monkeypatch.setattr(llm, "_live_chat", fake_live_chat)

    llm.make_live_note_section(
        "TCP delivers data reliably.",
        "TCP",
        output_language=language,
    )

    assert f"all learner-facing content in {language}" in captured["system"]
    assert f"Write the bullets in {language}" in captured["user"]


def test_make_live_diagram_requires_lr_and_at_most_six_nodes(monkeypatch):
    result = {
        "flowchart": 'flowchart LR\nA["Send data"] --> B["Receive data"]',
        "syllabus_topics": ["Reliable delivery"],
        "covered_syllabus_topics": ["Reliable delivery"],
    }
    monkeypatch.setattr(llm, "_live_chat", lambda *_args, **_kwargs: json.dumps(result))

    assert llm.make_live_diagram(
        "TCP acknowledges data.",
        "TCP reliability",
        syllabus_text="Reliable delivery",
    ) == result

    result["flowchart"] = 'flowchart TD\nA["Send data"] --> B["Receive data"]'
    with pytest.raises(ValueError, match="flowchart LR"):
        llm.make_live_diagram("TCP acknowledges data.", "TCP reliability")


def test_live_chat_uses_fast_models_with_twelve_second_timeout(monkeypatch):
    monkeypatch.setattr(llm.config, "GROQ_API_KEY", "groq-key")
    monkeypatch.setattr(llm.config, "GEMINI_API_KEY", "")
    monkeypatch.setattr(llm.config, "OPENROUTER_API_KEY", "")
    attempts = []

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            attempts.append(kwargs["model"])
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="fast response"))]
            )

    class FakeGroq:
        def __init__(self, **kwargs):
            assert kwargs["timeout"] == 12
            assert kwargs["max_retries"] == 0
            self.chat = SimpleNamespace(completions=FakeCompletions)

    monkeypatch.setattr(llm, "Groq", FakeGroq)

    assert llm._live_chat("system", "user") == "fast response"
    assert attempts == ["openai/gpt-oss-20b"]


def test_live_chat_falls_back_to_gemini_with_twelve_second_timeout(monkeypatch):
    monkeypatch.setattr(llm.config, "GROQ_API_KEY", "groq-key")
    monkeypatch.setattr(llm.config, "GEMINI_API_KEY", "gemini-key")
    monkeypatch.setattr(llm.config, "GEMINI_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr(llm.config, "OPENROUTER_API_KEY", "")
    client_options = []

    class FakeCompletions:
        @staticmethod
        def create(**_kwargs):
            raise APIConnectionError(message="offline", request=None)

    class FakeGroq:
        def __init__(self, **kwargs):
            client_options.append(kwargs)
            self.chat = SimpleNamespace(completions=FakeCompletions)

    def fake_http_chat(*args, **kwargs):
        assert args[2] == "gemini-2.5-flash"
        assert kwargs["timeout"] == 12
        return "Gemini fast response"

    monkeypatch.setattr(llm, "Groq", FakeGroq)
    monkeypatch.setattr(llm, "_http_chat", fake_http_chat)

    assert llm._live_chat("system", "user") == "Gemini fast response"
    assert [options["timeout"] for options in client_options] == [12, 12]


def test_make_flashcards_requires_requested_count(monkeypatch):
    monkeypatch.setattr(
        llm,
        "_chat",
        lambda *_args, **_kwargs: json.dumps(
            [{"front": "Question", "back": "Answer"}]
        ),
    )

    with pytest.raises(ValueError, match="expected exactly 2"):
        llm.make_flashcards("Lecture text.", n=2)


@pytest.mark.parametrize("language", ["English", "Hindi", "Kannada"])
def test_study_generators_use_selected_output_language(monkeypatch, language):
    system_prompts = []
    quiz = {
        "type": "mcq",
        "question": "Question?",
        "options": ["A", "B", "C", "D"],
        "answer": 0,
        "explanation": "Answer explanation.",
    }

    def fake_chat(system, *_args, **_kwargs):
        system_prompts.append(system)
        if "exam questions" in system:
            return json.dumps([quiz])
        if "flashcards" in system:
            return json.dumps([{"front": "Question", "back": "Answer"}])
        return "Study notes"

    monkeypatch.setattr(llm, "_chat", fake_chat)

    llm.make_notes("Lecture text.", output_language=language)
    llm.make_quiz("Lecture text.", n=1, output_language=language)
    llm.make_flashcards("Lecture text.", n=1, output_language=language)

    assert len(system_prompts) == 3
    assert all(
        f"all learner-facing content in {language}" in prompt
        for prompt in system_prompts
    )


def test_study_generators_reject_unsupported_output_language():
    with pytest.raises(ValueError, match="Unsupported study output language"):
        llm.make_notes("Lecture text.", output_language="French")


def test_normalise_mixed_quiz_answers():
    quiz = _normalise_quiz(
        [
            {
                "type": "multiple choice",
                "question": "Which protocol is reliable?",
                "options": ["UDP", "TCP", "IP", "ARP"],
                "answer": "B",
            },
            {"type": "true/false", "question": "TCP is connection-oriented.", "answer": "true"},
            {"type": "short answer", "question": "Expand TCP.", "answer": "Transmission Control Protocol"},
        ]
    )

    assert quiz[0]["type"] == "mcq"
    assert quiz[0]["answer"] == 1
    assert quiz[1]["type"] == "true_false"
    assert quiz[1]["answer"] is True
    assert quiz[2]["answer"] == "Transmission Control Protocol"


def test_normalise_quiz_rejects_invalid_option_index():
    with pytest.raises(ValueError, match="out-of-range"):
        _normalise_quiz(
            [
                {
                    "type": "mcq",
                    "question": "Question?",
                    "options": ["A", "B", "C", "D"],
                    "answer": 5,
                }
            ]
        )


def test_make_quiz_requires_requested_question_count(monkeypatch):
    question = {
        "type": "mcq",
        "question": "Which protocol is reliable?",
        "options": ["UDP", "TCP", "IP", "ARP"],
        "answer": 1,
        "explanation": "TCP provides reliable delivery.",
    }
    monkeypatch.setattr(llm, "_chat", lambda *_args, **_kwargs: json.dumps([question]))

    with pytest.raises(ValueError, match="expected exactly 2"):
        llm.make_quiz("TCP is reliable.", n=2)


def test_make_quiz_rejects_non_mcq_questions(monkeypatch):
    question = {
        "type": "short_answer",
        "question": "What does TCP provide?",
        "answer": "Reliable delivery",
    }
    monkeypatch.setattr(llm, "_chat", lambda *_args, **_kwargs: json.dumps([question]))

    with pytest.raises(ValueError, match="multiple choice question with four options"):
        llm.make_quiz("TCP provides reliable delivery.", n=1)


def test_valid_mcq_quiz_requires_four_options_on_all_ten_questions():
    quiz = [
        {
            "type": "mcq",
            "question": f"Question {index}?",
            "options": ["A", "B", "C", "D"],
            "answer": 0,
        }
        for index in range(10)
    ]

    assert llm.is_valid_mcq_quiz(quiz)
    quiz[-1]["options"] = ["A", "B", "C"]
    assert not llm.is_valid_mcq_quiz(quiz)


@pytest.mark.parametrize(
    "diagram",
    [
        "flowchart TD\nA --> B",
        "flowchart LR\nA --> B",
        "graph TD\nA --> B",
        "graph LR\nA --> B",
        "sequenceDiagram\nAlice->>Bob: Hello",
        "classDiagram\nClass01 <|-- Class02",
        "stateDiagram-v2\n[*] --> Active",
    ],
)
def test_mermaid_validation_accepts_supported_diagram_headers(diagram):
    assert llm.is_simple_flowchart(diagram)


def test_mermaid_validation_rejects_unknown_diagram_header():
    assert not llm.is_simple_flowchart("unknownDiagram\nA --> B")


def test_chat_reports_groq_connection_failure(monkeypatch):
    monkeypatch.setattr(llm.config, "GROQ_API_KEY", "groq-key")
    monkeypatch.setattr(llm.config, "GEMINI_API_KEY", "")
    monkeypatch.setattr(llm.config, "OPENROUTER_API_KEY", "")
    client_options = {}
    attempted_models = []

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            attempted_models.append(kwargs["model"])
            raise APIConnectionError(message="Connection error", request=None)

    class FakeGroq:
        def __init__(self, **kwargs):
            client_options.update(kwargs)
            self.chat = type("Chat", (), {"completions": FakeCompletions})()

    monkeypatch.setattr(llm, "Groq", FakeGroq)

    with pytest.raises(llm.GroqConnectionError, match="Check internet access"):
        llm._chat("system", "user")
    assert client_options["timeout"] == 20
    assert client_options["max_retries"] == 0
    assert attempted_models == [
        llm.config.LLM_MODEL,
        *[model for model in llm.FALLBACK_MODELS if model != llm.config.LLM_MODEL],
    ]


def test_chat_falls_back_after_rate_limit_and_skips_failed_model(monkeypatch):
    monkeypatch.setattr(llm.config, "GROQ_API_KEY", "groq-key")
    monkeypatch.setattr(llm.config, "GEMINI_API_KEY", "")
    monkeypatch.setattr(llm.config, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(llm.config, "LLM_MODEL", "qwen/qwen3.8-27b")
    attempted_models = []

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            model = kwargs["model"]
            attempted_models.append(model)
            if model == "qwen/qwen3.8-27b":
                response = httpx.Response(
                    429, request=httpx.Request("POST", "https://api.groq.com")
                )
                raise RateLimitError("Rate limit", response=response, body=None)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="  recovered  "))]
            )

    class FakeGroq:
        def __init__(self, **_kwargs):
            self.chat = SimpleNamespace(
                completions=FakeCompletions
            )

    monkeypatch.setattr(llm, "Groq", FakeGroq)

    assert llm._chat("system", "user") == "recovered"
    assert attempted_models == ["qwen/qwen3.8-27b", "openai/gpt-oss-20b"]


def test_chat_falls_back_from_groq_to_gemini(monkeypatch):
    monkeypatch.setattr(llm.config, "GROQ_API_KEY", "groq-key")
    monkeypatch.setattr(llm.config, "GEMINI_API_KEY", "gemini-key")
    monkeypatch.setattr(llm.config, "GEMINI_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr(llm.config, "OPENROUTER_API_KEY", "")
    monkeypatch.setattr(llm.config, "LLM_MODEL", "openai/gpt-oss-120b")
    attempts = []

    class FakeCompletions:
        @staticmethod
        def create(**kwargs):
            attempts.append(("Groq", kwargs["model"]))
            raise APIConnectionError(message="Connection error", request=None)

    class FakeGroq:
        def __init__(self, **_kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions)

    def fake_post(url, **kwargs):
        assert kwargs["timeout"] == 20
        attempts.append(("Gemini", kwargs["json"]["model"]))
        assert url == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        assert kwargs["headers"]["Authorization"] == "Bearer gemini-key"
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "choices": [{"message": {"content": " Gemini result "}}]
            },
        )

    monkeypatch.setattr(llm, "Groq", FakeGroq)
    monkeypatch.setattr(llm.requests, "post", fake_post)

    assert llm._chat("system", "user") == "Gemini result"
    assert attempts == [
        ("Groq", llm.config.LLM_MODEL),
        ("Groq", "qwen/qwen3.8-27b"),
        ("Groq", "openai/gpt-oss-20b"),
        ("Gemini", llm.config.GEMINI_MODEL),
    ]


def test_chat_falls_back_from_gemini_404_to_openrouter(monkeypatch):
    monkeypatch.setattr(llm.config, "GROQ_API_KEY", "")
    monkeypatch.setattr(llm.config, "GEMINI_API_KEY", "gemini-key")
    monkeypatch.setattr(llm.config, "GEMINI_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr(llm.config, "OPENROUTER_API_KEY", "openrouter-key")
    monkeypatch.setattr(
        llm.config,
        "OPENROUTER_MODEL",
        "nvidia/nemotron-3-ultra-550b-a55b:free",
    )
    attempts = []

    def fake_post(url, **kwargs):
        assert kwargs["timeout"] == 20
        model = kwargs["json"]["model"]
        attempts.append(model)
        if "generativelanguage.googleapis.com" in url:
            response = httpx.Response(
                404, request=httpx.Request("POST", url)
            )
            raise requests.HTTPError("model not found", response=response)
        assert url == "https://openrouter.ai/api/v1/chat/completions"
        assert kwargs["headers"]["Authorization"] == "Bearer openrouter-key"
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "choices": [{"message": {"content": " OpenRouter result "}}]
            },
        )

    monkeypatch.setattr(llm.requests, "post", fake_post)

    assert llm._chat("system", "user") == "OpenRouter result"
    assert attempts == [llm.config.GEMINI_MODEL, llm.config.OPENROUTER_MODEL]


def test_chat_falls_back_from_gemini_timeout_to_openrouter(monkeypatch):
    monkeypatch.setattr(llm.config, "GROQ_API_KEY", "")
    monkeypatch.setattr(llm.config, "GEMINI_API_KEY", "gemini-key")
    monkeypatch.setattr(llm.config, "GEMINI_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr(llm.config, "OPENROUTER_API_KEY", "openrouter-key")
    monkeypatch.setattr(
        llm.config,
        "OPENROUTER_MODEL",
        "nvidia/nemotron-3-ultra-550b-a55b:free",
    )
    attempts = []

    def fake_post(url, **kwargs):
        model = kwargs["json"]["model"]
        attempts.append(model)
        if "generativelanguage.googleapis.com" in url:
            raise requests.Timeout("request timed out")
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "choices": [{"message": {"content": "OpenRouter recovered"}}]
            },
        )

    monkeypatch.setattr(llm.requests, "post", fake_post)

    assert llm._chat("system", "user") == "OpenRouter recovered"
    assert attempts == [llm.config.GEMINI_MODEL, llm.config.OPENROUTER_MODEL]


def test_chat_skips_providers_without_api_keys(monkeypatch):
    monkeypatch.setattr(llm.config, "GROQ_API_KEY", "")
    monkeypatch.setattr(llm.config, "GEMINI_API_KEY", "")
    monkeypatch.setattr(llm.config, "OPENROUTER_API_KEY", "")

    with pytest.raises(llm.GroqRequestError, match="No LLM providers"):
        llm._chat("system", "user")
