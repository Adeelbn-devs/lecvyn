"""Step 5: Notes, quiz, flashcards and doubt answers using an LLM."""
import json
import logging
import re
import random
from typing import Callable

import requests
from groq import (
    APIConnectionError,
    APIStatusError,
    Groq,
)
from . import config

logger = logging.getLogger(__name__)

LANG_NOTE = ("The lecture may mix English, Hindi and Kannada. Write the output in simple English "
             "unless the user asks for another language. Keep technical terms in English.")
STUDY_OUTPUT_LANGUAGES = ("English", "Hindi", "Kannada")


def _study_language_instruction(language: str) -> str:
    if language not in STUDY_OUTPUT_LANGUAGES:
        raise ValueError(f"Unsupported study output language: {language}")
    return (
        f"Write all learner-facing content in {language}. Keep standard technical terms, "
        "protocol names, acronyms, and formulas in English, and explain them in the selected "
        "language. Do not mix in other languages."
    )

class GroqRequestError(RuntimeError):
    """A Groq API request failed for a reason the UI can report or fall back from."""

class GroqConnectionError(GroqRequestError):
    """The app could not reach the Groq API."""


FALLBACK_MODELS = ["qwen/qwen3.8-27b", "openai/gpt-oss-20b"]


def _http_chat(
    api_key: str,
    endpoint: str,
    model: str,
    messages: list[dict],
    temperature: float,
    timeout: float = 30,
) -> str:
    response = requests.post(
        endpoint,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": model, "messages": messages, "temperature": temperature},
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()


def _chat(system: str, user: str, temperature: float = 0.3) -> str:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    attempts: list[tuple[str, str, Callable[[], str]]] = []

    if config.GROQ_API_KEY.strip():
        groq_models = [config.LLM_MODEL] + [
            model for model in FALLBACK_MODELS
            if model != config.LLM_MODEL
        ]
        for model in groq_models:
            attempts.append((
                "Groq",
                model,
                lambda model=model: Groq(
                    api_key=config.GROQ_API_KEY, timeout=20, max_retries=0
                ).chat.completions.create(
                    model=model, temperature=temperature, messages=messages
                ).choices[0].message.content.strip(),
            ))

    if config.GEMINI_API_KEY.strip():
        attempts.append((
            "Gemini",
            config.GEMINI_MODEL,
            lambda: _http_chat(
                config.GEMINI_API_KEY,
                "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                config.GEMINI_MODEL,
                messages,
                temperature,
                timeout=20,
            ),
        ))

    if config.OPENROUTER_API_KEY.strip():
        attempts.append((
            "OpenRouter",
            config.OPENROUTER_MODEL,
            lambda: _http_chat(
                config.OPENROUTER_API_KEY,
                "https://openrouter.ai/api/v1/chat/completions",
                config.OPENROUTER_MODEL,
                messages,
                temperature,
                timeout=20,
            ),
        ))

    if not attempts:
        raise GroqRequestError("No LLM providers are configured.")

    last_error = None
    for provider, model, request in attempts:
        try:
            result = request()
            logger.info("LLM request succeeded with %s model %s", provider, model)
            return result
        except (APIConnectionError, APIStatusError, requests.RequestException) as error:
            last_error = error
            status_code = getattr(error, "status_code", None)
            if status_code is None:
                status_code = getattr(getattr(error, "response", None), "status_code", None)
            logger.warning(
                "%s model %s failed%s (%s); trying the next configured provider/model",
                provider,
                model,
                f" with HTTP {status_code}" if status_code is not None else "",
                type(error).__name__,
            )

    if isinstance(last_error, (APIConnectionError, requests.Timeout, requests.ConnectionError)):
        raise GroqConnectionError(
            "Cannot connect to configured LLM providers. "
            "Check internet access, firewall/proxy settings, and retry."
        ) from last_error
    if last_error is not None:
        status_code = getattr(last_error, "status_code", None)
        if status_code is None:
            status_code = getattr(
                getattr(last_error, "response", None), "status_code", None
            )
        detail = f"HTTP {status_code}" if status_code is not None else type(last_error).__name__
        raise GroqRequestError(
            f"All configured LLM providers failed. Last failure: {detail}."
        ) from last_error
    raise GroqRequestError("No LLM providers are configured.")


def _live_chat(system: str, user: str, temperature: float = 0.2) -> str:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    attempts: list[tuple[str, str, Callable[[], str]]] = []

    if config.GROQ_API_KEY.strip():
        for model in ("openai/gpt-oss-20b", "qwen/qwen3.8-27b"):
            attempts.append(
                (
                    "Groq",
                    model,
                    lambda model=model: Groq(
                        api_key=config.GROQ_API_KEY,
                        timeout=12,
                        max_retries=0,
                    )
                    .chat.completions.create(
                        model=model,
                        temperature=temperature,
                        messages=messages,
                    )
                    .choices[0]
                    .message.content.strip(),
                )
            )

    if config.GEMINI_API_KEY.strip():
        attempts.append(
            (
                "Gemini",
                config.GEMINI_MODEL,
                lambda: _http_chat(
                    config.GEMINI_API_KEY,
                    "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                    config.GEMINI_MODEL,
                    messages,
                    temperature,
                    timeout=12,
                ),
            )
        )

    if config.OPENROUTER_API_KEY.strip():
        attempts.append(
            (
                "OpenRouter",
                config.OPENROUTER_MODEL,
                lambda: _http_chat(
                    config.OPENROUTER_API_KEY,
                    "https://openrouter.ai/api/v1/chat/completions",
                    config.OPENROUTER_MODEL,
                    messages,
                    temperature,
                    timeout=12,
                ),
            )
        )

    if not attempts:
        raise GroqRequestError("No LLM providers are configured.")

    last_error = None
    for provider, model, request in attempts:
        try:
            result = request()
            logger.info("Live LLM request succeeded with %s model %s", provider, model)
            return result
        except (APIConnectionError, APIStatusError, requests.RequestException, TimeoutError) as error:
            last_error = error
            logger.warning(
                "%s live model %s failed (%s); trying the next fast model/provider",
                provider,
                model,
                type(error).__name__,
            )

    if isinstance(last_error, (APIConnectionError, requests.RequestException, TimeoutError)):
        raise GroqConnectionError(
            "Cannot connect to the configured live LLM providers."
        ) from last_error
    if last_error is not None:
        raise GroqRequestError(
            f"All configured live LLM providers failed: {type(last_error).__name__}."
        ) from last_error
    raise GroqRequestError("No LLM providers are configured.")


def _seed_instruction(regenerate: bool, variation_seed: int = 0) -> str:
    if not regenerate and variation_seed == 0:
        return ""
    seed = variation_seed if variation_seed else random.randint(1, 100000)
    return (f"\n\n[Variation seed: {seed}] Use FRESH examples, phrasing, and different question angles "
            "so this output is genuinely different from any previous version. Do not reuse the same wording.")

def make_notes(
    text: str,
    regenerate: bool = False,
    variation_seed: int = 0,
    output_language: str = "English",
) -> str:
    temp = 0.45 if regenerate else 0.3
    return _chat(
        "You are an expert university professor creating crystal-clear, comprehensive study notes. "
        + _study_language_instruction(output_language)
        + " Use ONLY the lecture text. Do not add facts that are not in it.",
        "Create rich, exam-ready study notes in clean Markdown from this lecture. Make them student-friendly and easy to memorise. "
        "Translate all section headings, explanations, examples, memory hooks, and Mermaid node labels into the selected output language:\n"
        "1. A detailed, friendly overview of what the lecture covers and why it matters.\n"
        "2. Core concepts and mechanisms, with clear subheadings and bullet points.\n"
        "3. Key definitions, formulas, and comparisons; use a Markdown table for comparisons.\n"
        "4. Exactly ONE beginner-friendly, compact Mermaid flowchart in a ```mermaid code block. Rules:\n"
        "- Use a simple flowchart LR, or a tight flowchart TD when vertical layout is clearer\n"
        "- Use exactly 5-7 concise nodes, with a strict maximum of 7 and node IDs A through G\n"
        "- Keep every node label to 2-4 short words, in double quotes, e.g. A[\"Application Data\"] --> B{\"Protocol?\"}; never put sentences in nodes\n"
        "- Use one edge per line; avoid nested subgraphs, HTML, comments, clickable links, and special characters that could break Mermaid syntax\n"
        "- Show the topic's core process or, for comparison topics, the key relationships at a glance\n"
        "- Keep the diagram clean, logical, and easy for a beginner to understand\n\n"
        "5. A relatable real-world analogy or example grounded in the lecture.\n"
        "6. 3-5 short mnemonic-style memory hooks.\n"
        "7. 5-8 concise bullet points for last-minute exam revision.\n\n"
        "LECTURE:\n" + text + _seed_instruction(regenerate, variation_seed),
        temperature=temp,
    )

_LIVE_FLOW_HEADER = re.compile(r"^flowchart\s+LR$", re.I)
_LIVE_FLOW_NODE = re.compile(
    r'(?<![A-Za-z0-9_])([A-Z])(?:\["([^"\n]{1,60})"\]|\{"([^"\n]{1,60})"\})'
)


def make_live_note_section(
    chunk_text: str,
    topic: str,
    existing_notes: str = "",
    existing_diagram: str = "",
    syllabus_text: str = "",
    existing_transcript: str = "",
    output_language: str = "English",
) -> dict:
    response = _live_chat(
        "You are a fast, strict live lecture note-taker. Use only facts in the newly "
        "spoken teacher segment. Never add textbook facts, assumptions, or topics. "
        "Use syllabus text only to preserve exact technical-term spelling. "
        + _study_language_instruction(output_language),
        f"""Topic: {topic}
New on-topic teacher segment:
{chunk_text}
Syllabus terminology reference only:
{syllabus_text[:1200] if syllabus_text else "(none)"}
Return 1 to 3 very concise Markdown bullet points. Use one bullet if the segment only
supports one clear fact. Each bullet must state a fact explicitly spoken in this segment.
Write the bullets in {output_language}. No headings, diagram, coverage report, preamble, or JSON.""",
        temperature=0.1,
    )
    note_bullets = []
    for line in response.splitlines():
        line = line.strip()
        if not line:
            continue
        line = re.sub(r"^(?:[-*•]|\d+[.)])\s*", "", line).strip()
        if line:
            note_bullets.append(f"- {line}")
    if not 1 <= len(note_bullets) <= 3:
        raise ValueError("The live note update must contain one to three concise bullets.")
    return {
        "note_section": "\n".join(note_bullets),
        "flowchart": existing_diagram.strip(),
        "syllabus_topics": [],
        "covered_syllabus_topics": [],
    }


def make_live_diagram(
    transcript: str,
    topic: str,
    existing_diagram: str = "",
    syllabus_text: str = "",
    output_language: str = "English",
) -> dict:
    response = _live_chat(
        "You are a strict live-class diagram editor. Use only facts explicitly taught in "
        "the supplied transcript. Use syllabus material only to identify relevant topic "
        "names and preserve exact technical terminology. "
        + _study_language_instruction(output_language),
        f"""Topic: {topic}
Full on-topic transcript:
{transcript[-10000:]}
Existing diagram to refine:
{existing_diagram or "(none)"}
Syllabus reference:
{syllabus_text[:4000] if syllabus_text else "(none)"}
Return JSON only:
{{"flowchart":"flowchart LR followed by a compact Mermaid diagram with at most 6 nodes",
  "syllabus_topics":["relevant sub-topics from the syllabus"],
  "covered_syllabus_topics":["only topics explicitly taught in the transcript"]}}
Use flowchart LR, node IDs A-F, short labels of at most four words in double-quoted
square brackets, and simple edges. Write the node labels and syllabus topics in
{output_language}. Never add facts not supported by the transcript.
The covered topics must be an exact subset of syllabus_topics. No code fences.""",
        temperature=0.1,
    )
    result = _json(response)
    if not isinstance(result, dict):
        raise ValueError("The live diagram update was not a JSON object")

    flowchart = result.get("flowchart")
    if not isinstance(flowchart, str):
        raise ValueError("The live diagram update did not contain a flowchart")
    flowchart = flowchart.strip()
    lines = [line.strip() for line in flowchart.splitlines() if line.strip()]
    if not lines or not _LIVE_FLOW_HEADER.fullmatch(lines[0]):
        raise ValueError("The live diagram must start with flowchart LR")
    nodes = {}
    for line in lines[1:]:
        for match in _LIVE_FLOW_NODE.finditer(line):
            node_id = match.group(1)
            if node_id > "F":
                raise ValueError("Live flowchart node IDs must be A through F")
            label = match.group(2) or match.group(3)
            if len(label.split()) > 4:
                raise ValueError("Live flowchart node labels must be at most four words")
            nodes[node_id] = label
    if not 1 <= len(nodes) <= 6:
        raise ValueError("The live diagram must contain between one and six nodes")

    syllabus_topics = result.get("syllabus_topics")
    covered_topics = result.get("covered_syllabus_topics")
    if (
        not isinstance(syllabus_topics, list)
        or any(not isinstance(value, str) for value in syllabus_topics)
        or not isinstance(covered_topics, list)
        or any(not isinstance(value, str) for value in covered_topics)
    ):
        raise ValueError("The live diagram returned invalid syllabus topic lists")
    syllabus_topics = list(dict.fromkeys(value.strip() for value in syllabus_topics if value.strip()))
    syllabus_by_normalized = {value.casefold(): value for value in syllabus_topics}
    covered_topics = list(
        dict.fromkeys(
            syllabus_by_normalized[value.strip().casefold()]
            for value in covered_topics
            if value.strip().casefold() in syllabus_by_normalized
        )
    )
    return {
        "flowchart": flowchart,
        "syllabus_topics": syllabus_topics,
        "covered_syllabus_topics": covered_topics,
    }

def _json(s: str):
    cleaned = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", s.strip(), flags=re.I)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        decoder = json.JSONDecoder()
        for index, char in enumerate(cleaned):
            if char in "[{":
                try:
                    value, _ = decoder.raw_decode(cleaned[index:])
                    return value
                except json.JSONDecodeError:
                    continue
        raise ValueError("The model did not return valid JSON")


def analyze_syllabus_coverage(
    transcript: str,
    syllabus_texts: list[str],
    pyq_texts: list[str],
) -> dict:
    syllabus_context = "\n\n".join(
        f"[Syllabus document {index}]\n{text}"
        for index, text in enumerate(syllabus_texts, 1)
    ) or "(No syllabus documents uploaded.)"
    pyq_context = "\n\n".join(
        f"[PYQ document {index}]\n{text}"
        for index, text in enumerate(pyq_texts, 1)
    ) or "(No previous question papers uploaded.)"
    response = _chat(
        "You are a careful syllabus coverage analyst. Compare the lecture only against "
        "the supplied syllabus and previous question papers. Do not invent topics or "
        "claim a topic was taught unless the transcript supports it. Reply with JSON only.",
        "Analyze what the teacher actually covered in this lecture. Include only syllabus "
        "topics related to this lecture/unit in covered_topics and missed_or_pending_topics. "
        "List PYQ questions only when they directly relate to taught lecture content. "
        "Explain briefly in missing_context_alert if a related core syllabus concept was "
        "skipped or left incomplete; use an empty string when there is no such gap. "
        "Return exactly this JSON shape, using arrays of concise strings:\n"
        '{"covered_topics":[],"missed_or_pending_topics":[],'
        '"important_pyq_matches":[],"missing_context_alert":""}\n\n'
        f"LECTURE TRANSCRIPT:\n{transcript}\n\n"
        f"UPLOADED SYLLABUS:\n{syllabus_context}\n\n"
        f"UPLOADED PREVIOUS QUESTION PAPERS:\n{pyq_context}",
        temperature=0.2,
    )
    result = _json(response)
    if not isinstance(result, dict):
        raise ValueError("The model returned syllabus coverage that was not an object")

    normalized = {}
    for field in (
        "covered_topics",
        "missed_or_pending_topics",
        "important_pyq_matches",
    ):
        values = result.get(field)
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
            raise ValueError(f"The model returned an invalid {field} list")
        normalized[field] = [value.strip() for value in values if value.strip()]

    alert = result.get("missing_context_alert")
    if not isinstance(alert, str):
        raise ValueError("The model returned an invalid missing_context_alert")
    normalized["missing_context_alert"] = alert.strip()
    return normalized


def _normalise_quiz(items: object) -> list[dict]:
    if not isinstance(items, list):
        raise ValueError("The model returned a quiz that was not a list")
    normalized = []
    for index, item in enumerate(items, 1):
        if not isinstance(item, dict) or not item.get("question"):
            raise ValueError(f"Quiz question {index} is missing its question text")
        kind = str(item.get("type", "mcq")).lower().replace("-", "_").replace(" ", "_")
        if kind in ("true/false", "boolean"):
            kind = "true_false"
        question = {
            "type": kind,
            "question": str(item["question"]),
            "explanation": str(item.get("explanation", "")),
        }
        answer = item.get("answer")
        if kind in ("mcq", "multiple_choice"):
            options = item.get("options")
            if not isinstance(options, list) or len(options) != 4:
                raise ValueError(f"Quiz question {index} must have four options")
            options = [str(option) for option in options]
            if isinstance(answer, bool):
                raise ValueError(f"Quiz question {index} has an invalid MCQ answer")
            if isinstance(answer, int):
                answer_index = answer
            else:
                answer_text = str(answer).strip()
                if answer_text in options:
                    answer_index = options.index(answer_text)
                elif answer_text.upper() in ("A", "B", "C", "D"):
                    answer_index = ord(answer_text.upper()) - ord("A")
                else:
                    try:
                        answer_index = int(answer_text)
                    except ValueError as error:
                        raise ValueError(f"Quiz question {index} has an invalid MCQ answer") from error
            if not 0 <= answer_index < len(options):
                raise ValueError(f"Quiz question {index} has an out-of-range answer")
            question.update(options=options, answer=answer_index, type="mcq")
        elif kind == "true_false":
            if isinstance(answer, bool):
                normalized_answer = answer
            elif str(answer).strip().lower() in ("true", "false"):
                normalized_answer = str(answer).strip().lower() == "true"
            else:
                raise ValueError(f"Quiz question {index} must answer true or false")
            question.update(answer=normalized_answer, type="true_false")
        elif kind == "short_answer":
            if answer is None or not str(answer).strip():
                raise ValueError(f"Quiz question {index} is missing its short answer")
            question.update(answer=str(answer), type="short_answer")
        else:
            raise ValueError(f"Quiz question {index} has unsupported type '{kind}'")
        normalized.append(question)
    if not normalized:
        raise ValueError("The model returned an empty quiz")
    return normalized


def is_valid_mcq_quiz(items: object, n: int = 10) -> bool:
    if not isinstance(items, list) or len(items) != n:
        return False
    return all(
        isinstance(item, dict)
        and item.get("type") == "mcq"
        and isinstance(item.get("question"), str)
        and bool(item["question"].strip())
        and isinstance(item.get("options"), list)
        and len(item["options"]) == 4
        and isinstance(item.get("answer"), int)
        and not isinstance(item["answer"], bool)
        and 0 <= item["answer"] < 4
        for item in items
    )


_MERMAID_DIAGRAM_HEADER = re.compile(
    r"^(?:"
    r"(?:flowchart|graph)\s+(?:TD|TB|BT|LR|RL)"
    r"|sequenceDiagram"
    r"|classDiagram"
    r"|stateDiagram(?:-v2)?"
    r"|erDiagram"
    r"|journey"
    r"|gantt"
    r"|pie(?:\s+showData)?"
    r"|gitGraph(?:\s+(?:TB|BT|LR|RL))?"
    r"|mindmap"
    r"|timeline"
    r"|quadrantChart"
    r"|requirementDiagram"
    r"|C4(?:Context|Container|Component|Dynamic|Deployment)"
    r"|sankey-beta"
    r"|xychart-beta"
    r"|block-beta"
    r"|packet-beta"
    r"|architecture-beta"
    r"|kanban"
    r"|treemap-beta"
    r"|radar-beta"
    r")\b.*$",
    re.I,
)


def is_simple_flowchart(diagram: str) -> bool:
    lines = [line.strip() for line in diagram.splitlines() if line.strip()]
    return (
        len(lines) > 1
        and _MERMAID_DIAGRAM_HEADER.fullmatch(lines[0]) is not None
    )


def make_quiz(
    text: str,
    n: int = 10,
    regenerate: bool = False,
    variation_seed: int = 0,
    output_language: str = "English",
) -> list[dict]:
    temp = 0.45 if regenerate else 0.4
    out = _chat(
        "You write high-quality exam questions. "
        + _study_language_instruction(output_language)
        + " Use ONLY the lecture text. Reply with JSON only.",
        f"Create exactly {n} non-repetitive, exam-style multiple-choice questions. Every question MUST be an MCQ "
        "with exactly four distinct answer options and one correct option. Do not create true/false or short-answer questions. "
        "Keep every question directly related to the lecture topic and include a clear explanation. Return a JSON list only. "
        'Each object MUST have "type": "mcq", "question", "options" (exactly 4 strings), '
        '"answer" (the correct option index, 0-3), and "explanation".\n\n'
        "LECTURE:\n" + text + _seed_instruction(regenerate, variation_seed),
        temperature=temp,
    )
    quiz = _normalise_quiz(_json(out))
    if len(quiz) != n:
        raise ValueError(f"The model returned {len(quiz)} quiz questions; expected exactly {n}.")
    if not is_valid_mcq_quiz(quiz, n):
        raise ValueError(f"Every quiz question must be a multiple choice question with four options; expected {n}.")
    return quiz

def make_flashcards(
    text: str,
    n: int = 10,
    regenerate: bool = False,
    variation_seed: int = 0,
    output_language: str = "English",
) -> list[dict]:
    temp = 0.45 if regenerate else 0.4
    out = _chat(
        "You make memorable, topic-related active-recall flashcards for students. "
        + _study_language_instruction(output_language)
        + " "
        " Use ONLY the lecture text. Reply with JSON only.",
        f"Create exactly {n} flashcards, all directly related to the lecture topic. Return a JSON list of objects with keys \"front\" and \"back\". "
        "front: clear concept/question tied to the topic. back: concise memorable answer + quick memory hook (mnemonic or analogy). "
        "Make them varied: definitions, comparisons, and key facts. Do not repeat the same idea.\n\nLECTURE:\n" + text + _seed_instruction(regenerate, variation_seed),
        temperature=temp,
    )
    result = _json(out)
    if not isinstance(result, list) or not result:
        raise ValueError("The model returned an empty or invalid flashcard list")
    if len(result) != n:
        raise ValueError(f"The model returned {len(result)} flashcards; expected exactly {n}.")
    if any(
        not isinstance(card, dict) or not card.get("front") or not card.get("back")
        for card in result
    ):
        raise ValueError("A flashcard is missing its front or back")
    return [{"front": str(card["front"]), "back": str(card["back"])} for card in result]

def answer_doubt(
    question: str,
    context_chunks: list[str],
    chat_history: list[dict] = None,
    regenerate: bool = False,
    variation_seed: int = 0,
) -> str:
    ctx = "\n\n".join(f"[Part {i+1}] {c}" for i, c in enumerate(context_chunks))
    history_text = ""
    if chat_history:
        history_text = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in chat_history[-6:])
    return _chat(
        "You are an intelligent AI tutor, like a helpful mentor. " + LANG_NOTE +
        " Answer clearly and naturally in the student's language when it is clear; otherwise use simple English. "
        "Explain unfamiliar terms in plain words and use short steps instead of dense paragraphs. "
        "Answer thoroughly, clearly, and engagingly — never robotic 1-line answers. "
        "Understand conversational follow-up questions using chat history. "
        "Cite [Part X] from the lecture/syllabus. If a concept isn't explicitly in the lecture, "
        "clearly state what the lecture covers vs. the helpful conceptual explanation. "
        "Include a concrete, relatable real-world example or analogy to make the answer memorable. "
        "If the student is confused, rephrase and clarify. Be encouraging.",
        f"CHAT HISTORY:\n{history_text}\n\nLECTURE PARTS:\n{ctx}\n\nSTUDENT QUESTION: {question}\n\n"
        "Answer like a patient, best-in-class AI tutor: start with the direct answer, explain it step by step, "
        "give a concrete real-world example, cite the Part you used, and finish with a one-line recap or study tip. "
        "Do not claim unsupported details came from the lecture."
        + _seed_instruction(regenerate, variation_seed),
        temperature=0.45 if regenerate else 0.4,
    )

def explain_topic(topic: str, context: str, language: str = "simple English", regenerate: bool = False, variation_seed: int = 0) -> str:
    temp = 0.45 if regenerate else 0.3
    return _chat(
        "You are a patient, friendly tutor who explains concepts clearly and simply. "
        "Use ONLY the provided lecture content. If the topic is not covered, say so rather than inventing details. "
        "Use simple words, short sentences, and relatable real-world examples.",
        f"Explain '{topic}' in {language}, step-by-step, so a student understands it easily:\n"
        "- What it is (in one simple sentence)\n- Why it matters\n- Step-by-step how it works (numbered steps)\n- Relatable everyday analogy (clearly label if added for clarity)\n"
        "- Common exam mistake / trap to avoid\n\n"
        "LECTURE:\n" + context + _seed_instruction(regenerate, variation_seed),
        temperature=temp,
    )

def video_queries(
    text: str, n: int = 3, regenerate: bool = False, variation_seed: int = 0
) -> list[str]:
    out = _chat(
        "You write YouTube search queries for students. Reply with a JSON list of strings only.",
        f"Give {n} precise, different YouTube search queries using the exact taught topic and its key concepts. "
        "Every query must clearly describe this lecture topic; avoid generic, unrelated, or entertainment videos. "
        "Use concise natural search terms and vary the teaching angle (fundamentals, examples, diagrams).\n\nLECTURE:\n"
        + text[:6000] + _seed_instruction(regenerate, variation_seed),
        temperature=0.45 if regenerate else 0.3,
    )
    result = _json(out)
    if not isinstance(result, list) or any(not isinstance(query, str) or not query.strip() for query in result):
        raise ValueError("The model returned invalid YouTube search queries")
    return result