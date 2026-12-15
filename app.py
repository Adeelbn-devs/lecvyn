"""LECVYN: multilingual lecture assistant. Run with ``streamlit run app.py``."""
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import html
import json
import random
import re
import tempfile
from datetime import date, datetime, time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from lecvyn import asr, chunker, config, db, llm, offtopic, videos
from lecvyn.demo_data import DEMO_LECTURES, load_demo_data
from lecvyn.documents import extract_resource_text
from lecvyn.store import ChunkStore
from lecvyn.subjects import EXAMPLE_TOPICS, SUBJECTS
from lecvyn.ui import (
    inject_global_css,
    render_coverage_card,
    render_hero_header,
    render_kpi_row,
    render_transcript_card,
)


APP_ICON = Path(__file__).resolve().parent / "assets" / "lecvyn-icon.png"
st.set_page_config(
    page_title="LECVYN",
    page_icon=str(APP_ICON),
    layout="wide",
    initial_sidebar_state="expanded",
)
db.init_db()

LANG_CODE = {"Auto-detect": None, "English": "en", "Hindi": "hi", "Kannada": "kn"}
LANGUAGES = list(LANG_CODE)
PAGES = [
    "Home",
    "Lectures",
    "Study",
    "Add lecture",
    "Ask AI",
    "Live class",
    "Syllabus",
    "Data Manager",
]
STUDY_SECTIONS = [
    "Notes",
    "Quiz & flashcards",
    "Explain simply",
    "Ask a doubt",
    "Videos",
    "Transcript",
]

NAV_LABELS = {
    "Home": "Home",
    "Lectures": "Lectures",
    "Study": "Study",
    "Add lecture": "Add lecture",
    "Ask AI": "Ask AI",
    "Live class": "Live class",
    "Syllabus": "Syllabus",
    "Data Manager": "Data Manager",
}

NAVIGATION_ALIASES = {
    "🏠 Home": "Home",
    "📚 Lectures": "Lectures",
    "🎓 Study": "Study",
    "➕ Add lecture": "Add lecture",
    "💬 Ask AI": "Ask AI",
    "🔴 Live class": "Live class",
    "📖 Syllabus": "Syllabus",
    "🗂️ Data Manager": "Data Manager",
}

if "next_navigation" in st.session_state:
    next_page = st.session_state.pop("next_navigation")
    st.session_state["navigation"] = NAVIGATION_ALIASES.get(next_page, next_page)
if "navigation" not in st.session_state:
    st.session_state["navigation"] = "Home"
st.session_state["navigation"] = NAVIGATION_ALIASES.get(
    st.session_state["navigation"],
    st.session_state["navigation"],
)
active_page = st.session_state["navigation"]
if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = False
inject_global_css(active_page, dark_mode=st.session_state["dark_mode"])


@st.cache_resource(show_spinner="Loading multilingual embedding model...")
def get_embed():
    from lecvyn.embedder import embed

    embed(["LECVYN ready"])
    return embed


@st.cache_resource
def _live_llm_executor():
    return ThreadPoolExecutor(max_workers=8, thread_name_prefix="lecvyn-live-llm")


def _navigate_to(page: str):
    st.session_state["next_navigation"] = page
    st.rerun()


def _timestamp(seconds) -> str:
    seconds = max(0, int(float(seconds or 0)))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def _chunk_source(lecture: dict, chunk: dict) -> str:
    if float(chunk.get("start", 0)) == 0 and float(chunk.get("end", 0)) == 0:
        return f'Transcript chunk {int(chunk.get("id", 0)) + 1}'
    return f'Lecture "{lecture["topic"]}" at {_timestamp(chunk["start"])}'


def _lecture_text(lecture: dict) -> str:
    return "\n\n".join(chunk["text"] for chunk in lecture["chunks"] if chunk.get("on_topic"))


def _render_notes(notes: str):
    parts = re.split(r"```mermaid\s*(.*?)```", notes, flags=re.IGNORECASE | re.DOTALL)
    for index, part in enumerate(parts):
        if index % 2 == 0:
            if part.strip():
                st.markdown(part)
            continue

        diagram = part.strip()
        diagram_b64 = base64.b64encode(diagram.encode("utf-8")).decode("ascii")
        fallback_b64 = base64.urlsafe_b64encode(diagram.encode("utf-8")).decode("ascii").rstrip("=")
        fallback_url = f"https://mermaid.ink/img/{fallback_b64}"
        component_html = f"""<!doctype html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
html, body {{ margin: 0; width: 100%; background: transparent; color: #141B38; }}
body {{ font-family: system-ui, sans-serif; }}
#diagram {{
  box-sizing: border-box;
  width: 100%;
  max-width: 748px;
  margin: 0 auto;
  background: #EDE8F5;
  border: 1px solid #ADBBDA;
  border-radius: 10px;
  padding: 14px;
  overflow: visible;
}}
#diagram svg {{
  max-width: 720px;
  max-height: 360px;
  width: 100%;
  height: auto;
  margin: 0 auto;
  display: block;
}}
#fallback {{ display: block; max-width: 720px; max-height: 360px; width: 100%; height: auto; margin: 0 auto; }}
</style>
</head>
<body>
<div id="diagram">
  <img id="fallback" data-src="{fallback_url}" alt="Mermaid diagram" style="display:none">
</div>
<script>
const encodedDiagram = "{diagram_b64}";
const binary = atob(encodedDiagram);
const bytes = Uint8Array.from(binary, character => character.charCodeAt(0));
const source = new TextDecoder().decode(bytes);
const diagramContainer = document.getElementById("diagram");
const fallbackImage = document.getElementById("fallback");
let diagramElement;
function showFallback() {{
  if (diagramElement) diagramElement.remove();
  fallbackImage.src = fallbackImage.dataset.src;
  fallbackImage.style.display = "block";
  reportHeight();
}}
function reportHeight() {{
  const visual = diagramContainer.querySelector("svg") || fallbackImage;
  const svgHeight = visual.getBoundingClientRect().height;
  const finalHeight = Math.min(svgHeight + 30, 400);
  const height = Math.ceil(finalHeight);
  window.parent.postMessage(
    {{isStreamlitMessage: true, type: "streamlit:setFrameHeight", height}},
    "*"
  );
}}
const mermaidScript = document.createElement("script");
mermaidScript.src = "https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js";
mermaidScript.onload = async () => {{
  try {{
    mermaid.initialize({{
      startOnLoad: false,
      theme: "base",
      themeVariables: {{
        background: "#EDE8F5",
        primaryColor: "#EDE8F5",
        primaryTextColor: "#141B38",
        primaryBorderColor: "#3D52A0",
        lineColor: "#3D52A0",
        secondaryColor: "#ADBBDA",
        tertiaryColor: "#DCE2F2"
      }},
      flowchart: {{
        useMaxWidth: true,
        htmlLabels: true,
        curve: "basis",
        nodeSpacing: 25,
        rankSpacing: 35
      }},
      fontSize: 13,
      securityLevel: "strict"
    }});
    diagramElement = document.createElement("pre");
    diagramElement.className = "mermaid";
    diagramElement.textContent = source;
    diagramContainer.appendChild(diagramElement);
    await mermaid.run({{nodes: [diagramElement]}});
    const svg = diagramContainer.querySelector("svg");
    if (svg) {{
      svg.removeAttribute("height");
      svg.style.width = "100%";
      svg.style.maxWidth = "720px";
      svg.style.maxHeight = "360px";
      svg.style.height = "auto";
      svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
    }}
    fallbackImage.style.display = "none";
    requestAnimationFrame(reportHeight);
    if (window.ResizeObserver) {{
      new ResizeObserver(reportHeight).observe(diagramContainer);
    }}
  }} catch (error) {{
    console.error("Could not render Mermaid diagram:", error);
    showFallback();
  }}
}};
mermaidScript.onerror = showFallback;
document.head.appendChild(mermaidScript);
fallbackImage.addEventListener("load", reportHeight);
fallbackImage.addEventListener("error", reportHeight);
</script>
</body>
</html>"""
        components.html(component_html, height=400, scrolling=False)
        with st.expander("View Mermaid source"):
            st.code(diagram, language="mermaid")


def _generate_notes(
    lecture: dict,
    regenerate: bool = False,
    output_language: str = "English",
):
    notes = llm.make_notes(
        _lecture_text(lecture),
        regenerate=regenerate,
        variation_seed=random.randint(1, 100000) if regenerate else 0,
        output_language=output_language,
    )
    lecture["notes"] = notes
    lecture["notes_language"] = output_language
    db.update_lecture(
        lecture["id"],
        notes=notes,
        notes_language=output_language,
    )


def _save_processed_lecture(metadata: dict, transcript: str = "", uploaded=None) -> int:
    if uploaded is not None:
        suffix = Path(uploaded.name).suffix or ".audio"
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
                temp_file.write(uploaded.getvalue())
                temp_path = temp_file.name
            segments = asr.transcribe(temp_path, LANG_CODE[metadata["language"]])
            chunks = chunker.make_chunks(segments, config.CHUNK_SECONDS)
        finally:
            if temp_path and Path(temp_path).exists():
                Path(temp_path).unlink()
    else:
        if not transcript.strip():
            raise ValueError("Paste a transcript or upload an audio/video file.")
        chunks = chunker.text_to_chunks(transcript)

    if not chunks:
        raise ValueError("No speech or transcript text was found in the input.")
    filtered = offtopic.filter_chunks(
        chunks, get_embed(), metadata["topic"], float(metadata.get("threshold", 0.25))
    )
    saved_chunks = [
        {
            "id": int(c.get("id", i)),
            "start": float(c.get("start", 0)),
            "end": float(c.get("end", 0)),
            "text": c["text"],
            "score": float(c.get("score", 0)),
            "on_topic": bool(c.get("on_topic", True)),
            "boundary": bool(c.get("boundary", False)),
        }
        for i, c in enumerate(filtered)
    ]
    full_transcript = "\n\n".join(c["text"] for c in saved_chunks)
    lecture_id = db.save_lecture(
        {
            **metadata,
            "transcript": full_transcript,
            "chunks": saved_chunks,
        }
    )
    return lecture_id


def _filter_live_chunks(
    chunks: list[dict],
    topic: str,
    threshold: float,
    syllabus_text: str = "",
) -> list[dict]:
    reference = topic
    if syllabus_text.strip():
        reference += f"\nSyllabus concepts and terminology:\n{syllabus_text[:4000]}"
    filtered = offtopic.filter_chunks(chunks, get_embed(), reference, threshold)
    return [
        {
            "id": int(chunk["id"]),
            "start": float(chunk["start"]),
            "end": float(chunk["end"]),
            "text": chunk["text"],
            "score": float(chunk.get("score", 0)),
            "on_topic": bool(chunk.get("on_topic", True)),
            "boundary": bool(chunk.get("boundary", False)),
        }
        for chunk in filtered
    ]


def _render_lecture_select(lectures: list[dict], key: str):
    if not lectures:
        st.info("No lectures yet. Add a lecture to get started.")
        return None
    labels = {
        lecture["id"]: f'{lecture["topic"]} · {lecture["lecture_date"] or "No date"}'
        for lecture in lectures
    }
    return st.selectbox(
        "Choose a lecture",
        options=list(labels),
        format_func=lambda lecture_id: labels[lecture_id],
        key=key,
    )


def _retrieve_lecture_chunks(lecture: dict, question: str, embed_fn) -> list[tuple[dict, float]]:
    eligible = [chunk for chunk in lecture["chunks"] if chunk.get("on_topic")]
    if not eligible:
        return []
    vectors = embed_fn([chunk["text"] for chunk in eligible])
    indexed_chunks = [{**chunk, "vec": vector} for chunk, vector in zip(eligible, vectors)]
    return ChunkStore(indexed_chunks).search(embed_fn([question])[0], k=3)


def _resource_matches(subject: str, question: str, embed_fn) -> list[tuple[dict, float]]:
    if not subject:
        return []
    documents = db.list_syllabus(subject)
    if not documents:
        return []
    resource_store = ChunkStore.from_documents(documents, embed_fn)
    return resource_store.search(embed_fn([question])[0], k=5)


def _coverage_signature(transcript: str, documents: list[dict]) -> str:
    evidence = {
        "transcript": transcript,
        "documents": [
            {
                "id": document["id"],
                "category": document["category"],
                "filename": document["filename"],
                "content": document["content"],
            }
            for document in documents
        ],
    }
    return hashlib.sha256(
        json.dumps(evidence, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def _coverage_texts(documents: list[dict], category: str) -> list[str]:
    return [
        f'{document["filename"] or document["title"]}:\n{document["content"]}'
        for document in documents
        if document["category"] == category and document["content"].strip()
    ]


def _render_coverage_results(coverage: dict, has_syllabus: bool):
    render_coverage_card(
        coverage["covered_topics"],
        coverage["missed_or_pending_topics"],
        coverage["important_pyq_matches"],
    )

    alert = coverage["missing_context_alert"]
    if alert:
        st.warning(alert)
    elif has_syllabus:
        st.success("No missing core syllabus context was identified.")
    else:
        st.info("Upload a syllabus to assess missed or pending syllabus topics.")


def _render_syllabus_coverage(lecture: dict):
    documents = db.list_syllabus(lecture["subject"]) if lecture["subject"] else []
    syllabus_texts = _coverage_texts(documents, "Syllabus")
    pyq_texts = _coverage_texts(documents, "Previous Question Paper (PYQ)")
    transcript = _lecture_text(lecture)
    signature = _coverage_signature(
        transcript,
        [
            document
            for document in documents
            if document["category"] in ("Syllabus", "Previous Question Paper (PYQ)")
        ],
    )
    coverage = lecture.get("syllabus_coverage") or {}
    is_current = bool(coverage) and lecture.get("coverage_signature") == signature

    with st.container(border=True):
        st.subheader("Syllabus & Exam Coverage")
        if is_current:
            _render_coverage_results(coverage, has_syllabus=bool(syllabus_texts))
        elif not syllabus_texts and not pyq_texts:
            st.info(
                "Upload a Syllabus and/or Previous Question Paper for this subject "
                "in the Syllabus page to analyze coverage."
            )
        else:
            if coverage:
                st.info("The transcript or study resources changed; refresh the coverage analysis.")
            if not transcript.strip():
                st.info("There is no on-topic lecture transcript to analyze yet.")

        if transcript.strip() and (syllabus_texts or pyq_texts):
            button_label = "Re-analyze coverage" if coverage else "Analyze syllabus & PYQ coverage"
            if st.button(button_label, key=f"syllabus_coverage_{lecture['id']}"):
                try:
                    with st.spinner("Comparing the lecture with the syllabus and past papers..."):
                        result = llm.analyze_syllabus_coverage(
                            transcript,
                            syllabus_texts,
                            pyq_texts,
                        )
                        db.update_lecture(
                            lecture["id"],
                            syllabus_coverage=result,
                            coverage_signature=signature,
                        )
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not analyze syllabus coverage: {error}")


def _answer_question(
    lecture: dict,
    question: str,
    chat_history: list[dict] | None = None,
    regenerate: bool = False,
    variation_seed: int = 0,
) -> tuple[str, list[str]]:
    embed_fn = get_embed()
    hits = _retrieve_lecture_chunks(lecture, question, embed_fn)
    sources = []
    context = []
    for chunk, _score in hits:
        source = _chunk_source(lecture, chunk)
        sources.append(source)
        context.append(f"[{source}] {chunk['text']}")

    resource_hits = _resource_matches(lecture["subject"], question, embed_fn)
    for resource, score in resource_hits:
        if score >= 0.25:
            category = resource["category"]
            filename = resource["filename"]
            source = f'{category} "{filename}"'
            sources.append(source)
            context.append(f"[{source}] {resource['text']}")

    if not context:
        return "I could not find a relevant passage in this lecture or its saved study resources.", []
    return llm.answer_doubt(
        question,
        context,
        chat_history=chat_history,
        regenerate=regenerate,
        variation_seed=variation_seed,
    ), sources


def _render_chat(lecture: dict, key: str):
    history = st.session_state.setdefault(key, [])
    if not history:
        st.markdown("**Quick questions**")
        suggested_questions = [
            f"What are the key points in {lecture['topic']}?",
            f"Explain {lecture['topic']} in simple words.",
            f"Give me the important formulas or definitions from {lecture['topic']}.",
            f"What questions should I revise for {lecture['topic']}?",
        ]
        question_columns = st.columns(2)
        for index, suggested_question in enumerate(suggested_questions):
            if question_columns[index % 2].button(
                suggested_question,
                key=f"suggested_{key}_{index}",
                use_container_width=True,
            ):
                prior_history = list(history)
                history.append({"role": "user", "content": suggested_question})
                try:
                    answer, sources = _answer_question(
                        lecture,
                        suggested_question,
                        chat_history=prior_history,
                    )
                    response = {
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                        "question": suggested_question,
                    }
                    if not sources:
                        response["video_suggestions"], response["video_warnings"] = videos.suggest_with_status(
                            [suggested_question],
                            total=3,
                        )
                    history.append(response)
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not answer this question: {error}")
    if st.button("🧹 Clear Chat", key=f"clear_{key}"):
        st.session_state[key] = []
        st.rerun()
    for index, message in enumerate(history):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("sources"):
                st.caption("Sources: " + " · ".join(message["sources"]))
            for warning in message.get("video_warnings", []):
                st.warning(warning)
            for suggestion in message.get("video_suggestions", []):
                st.markdown(f'[{suggestion["title"]}]({suggestion["url"]})')
            if message.get("question") and message.get("sources"):
                if st.button(
                    "Generate again · explain another way",
                    key=f"regen_answer_{key}_{index}",
                ):
                    try:
                        answer, sources = _answer_question(
                            lecture,
                            message["question"],
                            chat_history=history[:max(0, index - 1)],
                            regenerate=True,
                            variation_seed=random.randint(1, 100000),
                        )
                        history[index].update(content=answer, sources=sources)
                        st.rerun()
                    except Exception as error:
                        st.error(f"Could not regenerate this explanation: {error}")

    question = st.chat_input("Ask a question about this lecture or syllabus", key=f"input_{key}")
    if question:
        prior_history = list(history)
        history.append({"role": "user", "content": question})
        try:
            answer, sources = _answer_question(
                lecture, question, chat_history=prior_history
            )
        except Exception as error:
            st.error(f"Could not answer this question: {error}")
            return
        response = {
            "role": "assistant",
            "content": answer,
            "sources": sources,
            "question": question,
        }
        if not sources:
            suggestions, warnings = videos.suggest_with_status([question], total=3)
            response["video_suggestions"] = suggestions
            response["video_warnings"] = warnings
        history.append(response)
        st.rerun()


def _render_study(lecture: dict):
    st.subheader(lecture["topic"])
    if lecture["is_demo"]:
        st.info("Sample lecture for exploring LECVYN. This is example content, not a real class.")
    st.caption(
        f'{lecture["subject"] or "General"} · {lecture["teacher"] or "Teacher not set"} · '
        f'{lecture["lecture_date"] or "Date not set"}'
    )
    _render_syllabus_coverage(lecture)
    chunks = lecture["chunks"]
    kept = [chunk for chunk in chunks if chunk.get("on_topic")]
    removed = len(chunks) - len(kept)
    st.subheader("Transcript summary")
    st.caption(
        f'**{len(chunks)} chunks** · ✅ {len(kept)} on-topic · ⚠️ {removed} off-topic · '
        f'Study topic: **{lecture["topic"]}**'
    )
    total_chunks = max(1, len(chunks))
    average_score = (
        sum(float(chunk.get("score", 0)) for chunk in chunks) / total_chunks
        if chunks else 0
    )
    render_kpi_row(
        [
            {"label": "Total chunks", "value": len(chunks), "icon": "▤", "progress": 1},
            {"label": "On-topic", "value": len(kept), "icon": "✓", "progress": len(kept) / total_chunks},
            {"label": "Filtered", "value": removed, "icon": "◇", "progress": removed / total_chunks},
            {"label": "Average score", "value": f"{average_score:.2f}", "icon": "✦", "progress": average_score},
        ]
    )
    with st.expander("📋 Chunk-by-chunk topic check", expanded=False):
        for index, chunk in enumerate(chunks, 1):
            text = chunk["text"][:500] + ("…" if len(chunk["text"]) > 500 else "")
            render_transcript_card(
                f'Chunk {index} · {_chunk_source(lecture, chunk)}',
                text,
                bool(chunk.get("on_topic")),
                chunk.get("score", 0),
            )

    study_language = st.selectbox(
        "Study material language",
        llm.STUDY_OUTPUT_LANGUAGES,
        key=f'study_language_{lecture["id"]}',
    )
    section_key = f'study_section_{lecture["id"]}'
    pending_section_key = f'next_study_section_{lecture["id"]}'
    if pending_section_key in st.session_state:
        st.session_state[section_key] = st.session_state.pop(pending_section_key)
    study_section = st.radio(
        "Study section",
        STUDY_SECTIONS,
        horizontal=True,
        key=section_key,
        label_visibility="collapsed",
    )
    if study_section == "Transcript":
        st.caption("Filtered passages stay visible so you can review what was excluded.")
        for chunk in chunks:
            source = _chunk_source(lecture, chunk)
            render_transcript_card(
                source,
                chunk["text"],
                bool(chunk.get("on_topic")),
                chunk.get("score", 0),
            )
        with st.expander("Correct transcript or change filter decisions"):
            edited_chunks = []
            for index, chunk in enumerate(chunks):
                include = st.checkbox(
                    f'Keep in study materials · chunk {index + 1}',
                    value=bool(chunk.get("on_topic")),
                    key=f'include_chunk_{lecture["id"]}_{index}',
                )
                corrected_text = st.text_area(
                    f'Chunk {index + 1}',
                    value=chunk["text"],
                    key=f'correct_chunk_{lecture["id"]}_{index}',
                )
                edited_chunks.append(
                    {**chunk, "text": corrected_text.strip(), "on_topic": include}
                )
            if st.button("Save transcript corrections", key=f'correct_save_{lecture["id"]}'):
                lecture["chunks"] = edited_chunks
                lecture["transcript"] = "\n\n".join(
                    chunk["text"] for chunk in edited_chunks if chunk["text"]
                )
                db.update_lecture(
                    lecture["id"],
                    chunks=edited_chunks,
                    transcript=lecture["transcript"],
                )
                st.success("Transcript corrections saved.")
                st.rerun()
        st.download_button(
            "Download transcript",
            lecture["transcript"],
            file_name=f'lecvyn_{lecture["id"]}_transcript.txt',
            mime="text/plain",
        )

    if study_section == "Notes":
        if not lecture.get("notes") and _lecture_text(lecture):
            try:
                with st.spinner("Auto-generating neat study notes…"):
                    _generate_notes(lecture, output_language=study_language)
                    st.toast("Notes auto-generated and saved.")
            except Exception as error:
                st.error(f"Could not auto-generate notes: {error}")

        notes_match_language = (
            lecture.get("notes_language", "English") == study_language
        )
        if lecture.get("notes") and notes_match_language:
            _render_notes(lecture["notes"])
            st.download_button(
                "Download notes (.md)",
                lecture["notes"],
                file_name=f'lecvyn_{lecture["id"]}_notes_{study_language.lower()}.md',
                mime="text/markdown",
            )
            if st.button(
                f"Generate again · new notes in {study_language}",
                key=f"regen_notes_{lecture['id']}_{study_language}",
            ):
                try:
                    _generate_notes(
                        lecture,
                        regenerate=True,
                        output_language=study_language,
                    )
                    st.toast("A fresh version of the notes was saved.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not regenerate notes: {error}")
        else:
            if lecture.get("notes"):
                st.info(
                    f'Saved notes are in {lecture.get("notes_language", "English")}. '
                    f'Generate notes in {study_language} to replace them.'
                )
            if st.button(
                f"Generate notes in {study_language}",
                key=f"notes_{lecture['id']}_{study_language}",
                type="primary",
            ):
                if not _lecture_text(lecture):
                    st.warning("There are no on-topic chunks. Review the filter threshold and add the lecture again.")
                else:
                    try:
                        _generate_notes(lecture, output_language=study_language)
                        st.toast(f"Notes in {study_language} generated and saved.")
                        st.rerun()
                    except Exception as error:
                        st.error(f"Could not generate notes: {error}")

        _render_study_next(lecture["id"], study_section)

    if study_section == "Quiz & flashcards":
        quiz_language_matches = (
            lecture.get("quiz_language", "English") == study_language
        )
        quiz_schema_valid = llm.is_valid_mcq_quiz(lecture.get("quiz"), n=10)
        quiz_ready = quiz_schema_valid and quiz_language_matches
        if not quiz_schema_valid and quiz_language_matches and not lecture["is_demo"] and _lecture_text(lecture):
            try:
                with st.spinner("Preparing your 10-question topic quiz…"):
                    lecture["quiz"] = llm.make_quiz(
                        _lecture_text(lecture),
                        n=10,
                        output_language=study_language,
                    )
                    lecture["quiz_language"] = study_language
                    db.update_lecture(
                        lecture["id"],
                        quiz=lecture["quiz"],
                        quiz_language=study_language,
                    )
                quiz_ready = True
            except Exception as error:
                st.error(f"Could not prepare the 10-question quiz: {error}")
        quiz_displayable = quiz_ready or (
            lecture["is_demo"]
            and quiz_language_matches
            and isinstance(lecture.get("quiz"), list)
            and bool(lecture["quiz"])
        )
        if not quiz_displayable and not _lecture_text(lecture):
            st.warning("There are no on-topic chunks to generate a quiz from.")
        if not quiz_ready and st.button(
            f"Generate 10-question quiz in {study_language}",
            key=f"quiz_{lecture['id']}_{study_language}",
            type="primary",
        ):
            if not _lecture_text(lecture):
                st.warning("There are no on-topic chunks. Review the filter threshold and add the lecture again.")
            else:
                try:
                    lecture["quiz"] = llm.make_quiz(
                        _lecture_text(lecture),
                        n=10,
                        output_language=study_language,
                    )
                    lecture["quiz_language"] = study_language
                    db.update_lecture(
                        lecture["id"],
                        quiz=lecture["quiz"],
                        quiz_language=study_language,
                    )
                    st.toast(f"Quiz in {study_language} generated and saved.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not generate the quiz: {error}")

        if lecture.get("quiz") and not quiz_language_matches:
            st.info(
                f'Saved quiz is in {lecture.get("quiz_language", "English")}. '
                f'Generate a quiz in {study_language} to replace it.'
            )
        flashcards_match_language = (
            lecture.get("flashcards_language", "English") == study_language
        )
        if (
            not lecture.get("flashcards")
            and flashcards_match_language
            and not lecture["is_demo"]
            and _lecture_text(lecture)
        ):
            try:
                with st.spinner("Preparing your revision flashcards…"):
                    lecture["flashcards"] = llm.make_flashcards(
                        _lecture_text(lecture),
                        output_language=study_language,
                    )
                    lecture["flashcards_language"] = study_language
                    db.update_lecture(
                        lecture["id"],
                        flashcards=lecture["flashcards"],
                        flashcards_language=study_language,
                    )
            except Exception as error:
                st.error(f"Could not prepare flashcards: {error}")
        if st.button(
            f"Generate flashcards in {study_language}",
            key=f"cards_{lecture['id']}_{study_language}",
        ):
            if not _lecture_text(lecture):
                st.warning("There are no on-topic chunks to generate flashcards from.")
            else:
                try:
                    lecture["flashcards"] = llm.make_flashcards(
                        _lecture_text(lecture),
                        output_language=study_language,
                    )
                    lecture["flashcards_language"] = study_language
                    db.update_lecture(
                        lecture["id"],
                        flashcards=lecture["flashcards"],
                        flashcards_language=study_language,
                    )
                    st.toast(f"Flashcards in {study_language} generated and saved.")
                except Exception as error:
                    st.error(f"Could not generate flashcards: {error}")
        if lecture.get("flashcards") and lecture.get("flashcards_language", "English") != study_language:
            st.info(
                f'Saved flashcards are in {lecture.get("flashcards_language", "English")}. '
                f'Generate flashcards in {study_language} to replace them.'
            )
        for index, question in enumerate(lecture["quiz"] if quiz_displayable else []):
            kind = question.get("type", "mcq").replace("_", " ").title()
            st.markdown(f'**Q{index + 1}. [{kind}] {question["question"]}**')
            answer = question.get("answer")
            if question.get("type") == "true_false":
                picked = st.radio(
                    "Choose true or false",
                    ["True", "False"],
                    key=f'tf_{lecture["id"]}_{index}',
                    horizontal=True,
                    label_visibility="collapsed",
                )
                if st.button("Check answer", key=f'check_tf_{lecture["id"]}_{index}'):
                    correct = picked.lower() == str(answer).lower()
                    (st.success if correct else st.error)(
                        f'{"Correct!" if correct else f"Answer: {answer}."} '
                        + question.get("explanation", "")
                    )
            elif question.get("options"):
                options = question["options"]
                picked = st.radio(
                    "Choose an answer",
                    options,
                    key=f'mcq_{lecture["id"]}_{index}',
                    label_visibility="collapsed",
                )
                if st.button("Check answer", key=f'check_mcq_{lecture["id"]}_{index}'):
                    answer_index = int(answer)
                    correct = picked == options[answer_index]
                    (st.success if correct else st.error)(
                        f'{"Correct!" if correct else f"Answer: {options[answer_index]}."} '
                        + question.get("explanation", "")
                    )
            else:
                if st.button("Show suggested answer", key=f'show_short_{lecture["id"]}_{index}'):
                    st.info(f'{answer}\n\n{question.get("explanation", "")}')

        if quiz_ready:
            st.caption(f"10 topic-related multiple-choice questions in {study_language} · 4 options each")
            if st.button(
                f"Generate again · new 10-question quiz in {study_language}",
                key=f"regen_quiz_{lecture['id']}_{study_language}",
            ):
                try:
                    lecture["quiz"] = llm.make_quiz(
                        _lecture_text(lecture),
                        n=10,
                        regenerate=True,
                        variation_seed=random.randint(1, 100000),
                        output_language=study_language,
                    )
                    lecture["quiz_language"] = study_language
                    db.update_lecture(
                        lecture["id"],
                        quiz=lecture["quiz"],
                        quiz_language=study_language,
                    )
                    st.toast("A fresh quiz was saved.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not regenerate the quiz: {error}")
        elif quiz_displayable:
            st.caption("Sample quiz preview · this example contains one question.")

        current_flashcards = (
            lecture["flashcards"]
            if lecture.get("flashcards_language", "English") == study_language
            else []
        )
        for index, card in enumerate(current_flashcards):
            with st.expander(f'Flashcard {index + 1}: {card["front"]}'):
                st.write(card["back"])
        if current_flashcards:
            if st.button(
                f"Generate again · new flashcards in {study_language}",
                key=f"regen_cards_{lecture['id']}_{study_language}",
            ):
                try:
                    lecture["flashcards"] = llm.make_flashcards(
                        _lecture_text(lecture),
                        regenerate=True,
                        variation_seed=random.randint(1, 100000),
                        output_language=study_language,
                    )
                    lecture["flashcards_language"] = study_language
                    db.update_lecture(
                        lecture["id"],
                        flashcards=lecture["flashcards"],
                        flashcards_language=study_language,
                    )
                    st.toast("Fresh flashcards were saved.")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not regenerate flashcards: {error}")

        _render_study_next(lecture["id"], study_section)

    if study_section == "Explain simply":
        explain_topic_key = f"explain_topic_{lecture['id']}"
        if explain_topic_key not in st.session_state:
            st.session_state[explain_topic_key] = lecture["topic"]
        topic = st.text_input("What should be explained?", key=explain_topic_key)
        language = st.selectbox(
            "Explain in",
            ["simple English", "simple Hindi", "simple Kannada"],
            key=f"explain_language_{lecture['id']}",
        )
        explanation_key = f'explanation_{lecture["id"]}'
        if (
            explanation_key not in st.session_state
            and topic.strip()
            and _lecture_text(lecture)
        ):
            try:
                with st.spinner("Preparing a simple revision explanation…"):
                    st.session_state[explanation_key] = {
                        "topic": topic.strip(),
                        "language": language,
                        "text": llm.explain_topic(topic, _lecture_text(lecture), language),
                    }
            except Exception as error:
                st.error(f"Could not prepare the simple explanation: {error}")
        if st.button("Explain simply", key=f"explain_{lecture['id']}", type="primary"):
            if not topic.strip():
                st.warning("Enter a topic to explain.")
            elif not _lecture_text(lecture):
                st.warning("There are no on-topic lecture passages to explain.")
            else:
                try:
                    st.session_state[explanation_key] = {
                        "topic": topic.strip(),
                        "language": language,
                        "text": llm.explain_topic(topic, _lecture_text(lecture), language),
                    }
                except Exception as error:
                    st.error(f"Could not explain this topic: {error}")
        explanation = st.session_state.get(explanation_key)
        if explanation and explanation["topic"] == topic.strip() and explanation["language"] == language:
            st.markdown(explanation["text"])
            if st.button("Generate again · explain this topic differently", key=f"regen_explain_{lecture['id']}"):
                try:
                    st.session_state[explanation_key] = {
                        "topic": topic.strip(),
                        "language": language,
                        "text": llm.explain_topic(
                            topic,
                            _lecture_text(lecture),
                            language,
                            regenerate=True,
                            variation_seed=random.randint(1, 100000),
                        ),
                    }
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not generate another explanation: {error}")

        _render_study_next(lecture["id"], study_section)

    if study_section == "Ask a doubt":
        _render_chat(lecture, f'chat_{lecture["id"]}')
        _render_study_next(lecture["id"], study_section)

    if study_section == "Videos":
        video_suggestions_key = f'video_suggestions_{lecture["id"]}'
        video_warnings_key = f'video_warnings_{lecture["id"]}'
        if (
            video_suggestions_key not in st.session_state
            and _lecture_text(lecture)
        ):
            try:
                with st.spinner("Finding ready-to-watch learning videos…"):
                    suggestions, warnings = videos.recommend(
                        _lecture_text(lecture),
                        lecture["topic"],
                        lecture["subject"],
                        total=5,
                    )
                    st.session_state[video_suggestions_key] = suggestions
                    st.session_state[video_warnings_key] = warnings
            except Exception as error:
                st.error(f"Could not prepare video suggestions: {error}")
        if st.button("Suggest learning videos", key=f"video_button_{lecture['id']}", type="primary"):
            if not _lecture_text(lecture):
                st.warning("There are no on-topic chunks to create video searches from.")
            else:
                try:
                    suggestions, warnings = videos.recommend(
                        _lecture_text(lecture),
                        lecture["topic"],
                        lecture["subject"],
                        total=5,
                    )
                    st.session_state[f'video_suggestions_{lecture["id"]}'] = suggestions
                    st.session_state[f'video_warnings_{lecture["id"]}'] = warnings
                    st.toast("Video suggestions ready.")
                except Exception as error:
                    st.error(f"Could not prepare video suggestions: {error}")
        for warning in st.session_state.get(f'video_warnings_{lecture["id"]}', []):
            st.warning(warning)
        for video in st.session_state.get(f'video_suggestions_{lecture["id"]}', []):
            if video.get("thumb"):
                st.image(video["thumb"], width=180)
            st.markdown(f'[{video["title"]}]({video["url"]})')
            if video.get("channel"):
                st.caption(video["channel"])
            if video.get("relevance"):
                st.caption(f'Relevance: {video["relevance"]}')
            if video.get("why"):
                st.caption(video["why"])
        if st.session_state.get(f'video_suggestions_{lecture["id"]}'):
            if st.button("Generate again · find other videos for this topic", key=f"regen_video_{lecture['id']}"):
                if not _lecture_text(lecture):
                    st.warning("There are no on-topic chunks to create video searches from.")
                else:
                    try:
                        suggestions, warnings = videos.recommend(
                            _lecture_text(lecture),
                            lecture["topic"],
                            lecture["subject"],
                            total=5,
                            regenerate=True,
                            variation_seed=random.randint(1, 100000),
                        )
                        st.session_state[f'video_suggestions_{lecture["id"]}'] = suggestions
                        st.session_state[f'video_warnings_{lecture["id"]}'] = warnings
                        st.toast("Different topic-focused video suggestions are ready.")
                        st.rerun()
                    except Exception as error:
                        st.error(f"Could not prepare video suggestions: {error}")
        _render_study_next(lecture["id"], study_section)


def _render_study_next(lecture_id, current_section: str):
    """Render a next-step action that advances the selected study section."""
    section_index = STUDY_SECTIONS.index(current_section)
    if section_index >= len(STUDY_SECTIONS) - 1:
        return
    next_section = STUDY_SECTIONS[section_index + 1]
    _, next_column = st.columns([3, 1])
    with next_column:
        if st.button(
            f"Next: {next_section}",
            type="primary",
            use_container_width=True,
            key=f"next_section_{lecture_id}_{section_index}",
        ):
            st.session_state[f"next_study_section_{lecture_id}"] = next_section
            st.rerun()


def page_home():
    lectures = db.list_lectures()
    syllabus = db.list_syllabus()
    subjects_count = len({item["subject"] for item in lectures if item["subject"]})
    total_chunks = sum(len(lecture["chunks"]) for lecture in lectures)

    with st.container(border=True, key="home_hero"):
        hero_copy, hero_summary = st.columns([1.55, 1], vertical_alignment="center")
        with hero_copy:
            st.markdown(
                """
                <div class="lec-home-eyebrow">LECVYN / COMMAND CENTER</div>
                <h1 class="lec-home-title lecvyn-hero-title">Listen once,<br>learn forever.</h1>
                <p class="lec-home-subtitle">
                    Turn lectures into clear notes, ready-to-review quizzes, flashcards,
                    and grounded answers — all in your private study space.
                </p>
                """,
                unsafe_allow_html=True,
            )
            launch_live, launch_upload = st.columns(2)
            if launch_live.button(
                "🔴 Start Live Class",
                key="home_start_live",
                type="primary",
                use_container_width=True,
            ):
                _navigate_to("Live class")
            if launch_upload.button(
                "➕ Add Lecture",
                key="home_upload_lecture",
                use_container_width=True,
            ):
                _navigate_to("Add lecture")
        with hero_summary:
            st.html(
                f"""
                <div class="lec-home-summary">
                    <p class="lec-home-summary-title">Your learning workspace</p>
                    <div class="lec-home-summary-grid">
                        <div class="lec-home-summary-item"><strong>{len(lectures)}</strong>Saved lectures</div>
                        <div class="lec-home-summary-item"><strong>{subjects_count}</strong>Subjects</div>
                        <div class="lec-home-summary-item"><strong>{len(syllabus)}</strong>Study resources</div>
                        <div class="lec-home-summary-item"><strong>{total_chunks}</strong>Transcript chunks</div>
                    </div>
                </div>
                """
            )

    demo_count = sum(1 for lecture in lectures if lecture["is_demo"])
    if demo_count < len(DEMO_LECTURES):
        st.info(
            "Want to explore the app first? Load sample lectures and matching syllabus notes "
            "for Computer Networks, ToC, SEP, Data Visualization, AI, Research Methodology, "
            "and Environmental Studies."
        )
        if st.button("Load sample subjects, lectures & syllabus", type="primary"):
            added_lectures, added_syllabus = load_demo_data()
            st.success(
                f"Added {added_lectures} sample lectures and {added_syllabus} syllabus examples."
            )
            st.rerun()

    max_count = max(1, len(lectures), len(syllabus), subjects_count)
    render_kpi_row(
        [
            {"label": "Saved lectures", "value": len(lectures), "icon": "▶", "progress": len(lectures) / max_count},
            {"label": "Study resources", "value": len(syllabus), "icon": "▤", "progress": len(syllabus) / max_count},
            {"label": "Subjects", "value": subjects_count, "icon": "◎", "progress": subjects_count / max_count},
        ]
    )
    left, right = st.columns([1.3, 1])
    with left:
        st.markdown(
            '<h2 class="lec-section-title">Recent lectures</h2>',
            unsafe_allow_html=True,
        )
        if not lectures:
            st.info("Your lecture library is empty. Add a recording or paste a transcript.")
        for lecture in lectures[:5]:
            with st.container(border=True):
                title_column, action_column = st.columns(
                    [0.72, 0.28],
                    vertical_alignment="center",
                )
                title_column.markdown(f'**{lecture["topic"]}**')
                subject_name = html.escape(lecture["subject"] or "General")
                title_column.markdown(
                    f'<span class="lec-subject-tag">{subject_name}</span>',
                    unsafe_allow_html=True,
                )
                title_column.caption(
                    f'{lecture["subject"] or "General"} · {lecture["lecture_date"] or "No date"}'
                )
                if lecture["is_demo"]:
                    title_column.markdown(
                        '<span class="lec-status-pill is-sample">📘 SAMPLE — example content</span>',
                        unsafe_allow_html=True,
                    )
                on_topic = sum(1 for chunk in lecture["chunks"] if chunk.get("on_topic"))
                filtered = len(lecture["chunks"]) - on_topic
                title_column.progress(
                    on_topic / max(1, len(lecture["chunks"])),
                    text=f"{on_topic} on-topic · {filtered} filtered",
                )
                if action_column.button(
                    "Open study →",
                    key=f'home_open_{lecture["id"]}',
                    type="secondary",
                    use_container_width=True,
                ):
                    st.session_state["selected_lecture_id"] = lecture["id"]
                    _navigate_to("Study")
    with right:
        with st.container(border=True):
            st.markdown(
                '<h2 class="lec-section-title">Your workflow</h2>',
                unsafe_allow_html=True,
            )
            st.markdown(
                "1. **Capture** a live class or upload a recording.\n"
                "2. **Focus** on the topic-relevant transcript.\n"
                "3. **Review** notes, quizzes, and flashcards.\n"
                "4. **Ask** grounded questions and explore resources."
            )
            st.divider()
            st.markdown("**Jump into a subject**")
            subject_lectures = {}
            for lecture in lectures:
                if lecture["subject"]:
                    subject_lectures.setdefault(lecture["subject"], lecture)
            quick_subjects = (
                list(subject_lectures)[:6]
                if subject_lectures
                else SUBJECTS[:6]
            )
            subject_columns = st.columns(2)
            for index, subject_name in enumerate(quick_subjects):
                if subject_columns[index % 2].button(
                    subject_name,
                    key=f"home_subject_{index}",
                    use_container_width=True,
                ):
                    if subject_name in subject_lectures:
                        st.session_state["selected_lecture_id"] = subject_lectures[subject_name]["id"]
                        _navigate_to("Study")
                    else:
                        st.session_state["add_lecture_subject"] = subject_name
                        _navigate_to("Add lecture")
        if not config.GROQ_API_KEY:
            st.warning("Groq API key is missing. Add it to `.env` to enable cloud transcription and AI.")
        st.caption("A YouTube API key is optional; without it LECVYN provides YouTube search links.")


def page_add_lecture(live_audio=None):
    render_hero_header(
        "Add a lecture",
        "Upload a recording or paste a transcript. Your topic helps LECVYN filter side conversations.",
        ["Audio & video", "Transcript"],
    )
    subject_choice = st.selectbox("Subject", SUBJECTS + ["Other"], key="add_lecture_subject")
    subject = (
        st.text_input("Enter subject", key="add_lecture_custom_subject")
        if subject_choice == "Other"
        else subject_choice
    )
    if subject_choice in EXAMPLE_TOPICS:
        st.caption(f'Example topic for {subject_choice}: {EXAMPLE_TOPICS[subject_choice]}')

    with st.form("lecture_form", clear_on_submit=False):
        topic = st.text_input(
            "Topic taught *",
            placeholder=f'e.g. {EXAMPLE_TOPICS.get(subject_choice, "Enter the topic taught")}',
        )
        second_row = st.columns(4)
        teacher = second_row[0].text_input("Teacher")
        lecture_date = second_row[1].date_input("Lecture date", value=date.today())
        start_time = second_row[2].time_input("Start time", value=time(9, 0))
        language = second_row[3].selectbox("Language spoken", LANGUAGES)
        threshold = st.slider(
            "Off-topic threshold",
            min_value=0.0,
            max_value=0.8,
            value=0.25,
            step=0.01,
            help="A higher value filters more chunks. Review filtered text before relying on the notes.",
        )
        source = st.radio("Lecture input", ["Audio / video file", "Paste transcript"], horizontal=True)
        uploaded = None
        transcript = ""
        if source == "Audio / video file":
            uploaded = st.file_uploader(
                "Audio or video",
                type=["mp3", "wav", "m4a", "mp4", "webm", "ogg", "mpeg", "mpga"],
            )
        else:
            transcript = st.text_area("Paste transcript", height=220)
        submit = st.form_submit_button("Process and save lecture", type="primary")

    if submit:
        if not topic.strip():
            st.error("Enter the topic taught before processing.")
        elif source == "Audio / video file" and uploaded is None:
            st.error("Choose an audio or video file.")
        else:
            metadata = {
                "subject": subject,
                "topic": topic,
                "teacher": teacher,
                "lecture_date": lecture_date.isoformat(),
                "start_time": start_time.strftime("%H:%M"),
                "language": language,
                "threshold": threshold,
            }
            try:
                with st.spinner("Transcribing, filtering, and saving the lecture..."):
                    lecture_id = _save_processed_lecture(metadata, transcript, uploaded)
                st.session_state["selected_lecture_id"] = lecture_id
                st.success("Lecture saved. Open Study to generate notes and quizzes.")
                _navigate_to("Study")
            except Exception as error:
                st.error(f"Could not process this lecture: {error}")


def page_lectures():
    render_hero_header(
        "Lecture timeline",
        "Browse your saved lectures, organized by date and subject.",
        ["Searchable library"],
    )
    all_lectures = db.list_lectures()
    total_chunks = sum(len(lecture["chunks"]) for lecture in all_lectures)
    kept_chunks = sum(
        1
        for lecture in all_lectures
        for chunk in lecture["chunks"]
        if chunk.get("on_topic")
    )
    render_kpi_row(
        [
            {"label": "Saved lectures", "value": len(all_lectures), "icon": "▶", "progress": 1 if all_lectures else 0},
            {"label": "Transcript chunks", "value": total_chunks, "icon": "▤", "progress": 1 if total_chunks else 0},
            {"label": "On-topic", "value": kept_chunks, "icon": "✓", "progress": kept_chunks / max(1, total_chunks)},
        ]
    )
    search_col, subject_col = st.columns([2, 1])
    query = search_col.text_input("Search lectures", placeholder="Topic, subject, or teacher")
    subjects = ["All subjects"] + sorted(
        {lecture["subject"] for lecture in all_lectures if lecture["subject"]}
    )
    subject_filter = subject_col.selectbox("Subject", subjects)
    lectures = db.list_lectures(query, subject_filter)
    if not lectures:
        st.info("No matching lectures. Add a lecture or change the search filters.")
        return
    for lecture in lectures:
        with st.container(border=True):
            title_column, action_column = st.columns(
                [0.72, 0.28],
                vertical_alignment="center",
            )
            with title_column:
                st.markdown(f'**{lecture["topic"]}**')
                subject_name = html.escape(lecture["subject"] or "General")
                st.markdown(
                    f'<span class="lec-subject-tag">{subject_name}</span>',
                    unsafe_allow_html=True,
                )
                st.caption(
                    f'{lecture["subject"] or "General"} · {lecture["teacher"] or "Teacher"} · '
                    f'{lecture["lecture_date"] or "Date not set"} · {len(lecture["chunks"])} chunks'
                )
                if lecture["is_demo"]:
                    st.markdown(
                        '<span class="lec-status-pill is-sample">📘 SAMPLE — example content</span>',
                        unsafe_allow_html=True,
                    )
                kept = sum(1 for chunk in lecture["chunks"] if chunk.get("on_topic"))
                st.caption(f"{kept} on-topic · {len(lecture['chunks']) - kept} filtered")
            if action_column.button(
                "Open study →",
                key=f'open_{lecture["id"]}',
                type="secondary",
                use_container_width=True,
            ):
                st.session_state["selected_lecture_id"] = lecture["id"]
                _navigate_to("Study")
            with action_column.expander("Delete"):
                confirm = st.checkbox(
                    f'Delete "{lecture["topic"]}"',
                    key=f'confirm_delete_{lecture["id"]}',
                )
                if st.button("Confirm delete", key=f'delete_{lecture["id"]}'):
                    if confirm:
                        db.delete_lecture(lecture["id"])
                        st.success("Lecture deleted.")
                        st.rerun()
                    else:
                        st.warning("Tick the confirmation box first.")


def page_study():
    render_hero_header(
        "Study workspace",
        "Review lecture transcripts and build focused study materials.",
        ["Notes", "Quizzes", "AI tutor"],
    )
    lectures = db.list_lectures()
    selected_id = st.session_state.get("selected_lecture_id")
    if selected_id not in {lecture["id"] for lecture in lectures}:
        selected_id = _render_lecture_select(lectures, "study_lecture")
    elif lectures:
        selected_id = st.selectbox(
            "Choose a lecture",
            options=[lecture["id"] for lecture in lectures],
            index=[lecture["id"] for lecture in lectures].index(selected_id),
            format_func=lambda lecture_id: next(
                f'{lecture["topic"]} · {lecture["lecture_date"] or "No date"}'
                for lecture in lectures
                if lecture["id"] == lecture_id
            ),
            key="study_lecture",
        )
    if selected_id is not None:
        st.session_state["selected_lecture_id"] = selected_id
        lecture = db.get_lecture(selected_id)
        if lecture:
            _render_study(lecture)


def page_ask_ai():
    render_hero_header(
        "Ask AI",
        "Get answers grounded in retrieved lecture passages and your saved subject resources.",
        ["Lecture-grounded answers", "Sources included"],
    )
    lectures = db.list_lectures()
    selected_id = _render_lecture_select(lectures, "ask_lecture")
    if selected_id is not None:
        lecture = db.get_lecture(selected_id)
        if lecture:
            _render_chat(lecture, f'ask_chat_{lecture["id"]}')


def _live_syllabus_text(subject: str) -> str:
    if not subject:
        return ""
    documents = db.list_syllabus(subject)
    return "\n\n".join(
        f'{document["filename"] or document["title"]}:\n{document["content"]}'
        for document in documents
        if document["category"] == "Syllabus"
    )[:12000]


def _notes_with_live_flowchart(notes: str, flowchart: str) -> str:
    if not flowchart.strip():
        return notes
    if re.search(r"```mermaid\s*.*?```", notes, flags=re.IGNORECASE | re.DOTALL):
        return notes
    block = f"```mermaid\n{flowchart.strip()}\n```"
    return f"{notes.rstrip()}\n\n## Live Flowchart\n\n{block}".strip()


def _clear_live_session():
    demo_streamer = st.session_state.get("live_demo_streamer")
    if demo_streamer and demo_streamer.snapshot()["running"]:
        demo_streamer.stop()
    transcriber = st.session_state.get("live_transcriber")
    if transcriber and not transcriber.snapshot()["finished"]:
        transcriber.stop()
    for key in (
        "live_transcriber",
        "live_filtered_chunks",
        "live_filtered_count",
        "live_started_at",
        "live_was_playing",
        "live_metadata",
        "live_notes_buffer",
        "live_notes",
        "live_notes_final",
        "live_flowchart",
        "live_syllabus_text",
        "live_syllabus_topics",
        "live_covered_syllabus_topics",
        "live_generation_errors",
        "live_finish_requested",
        "live_saved_lecture_id",
        "live_post_save_errors",
        "live_capture_mode",
        "live_audio_input_index",
        "live_last_audio_segment",
        "live_input_error",
        "live_demo_streamer",
        "live_note_jobs",
        "live_note_results",
        "live_note_next_index",
        "live_note_emit_index",
        "live_on_topic_count",
        "live_diagram_future",
        "live_diagram_update_requested",
    ):
        st.session_state.pop(key, None)


def _finish_live_class(live_chunks: list[dict], metadata: dict) -> tuple[int, list[str]]:
    if not live_chunks:
        raise ValueError("No transcribed audio is available to save.")

    output_language = metadata.get("notes_language", "English")
    started_at = st.session_state.get("live_started_at")
    transcript = "\n\n".join(chunk["text"] for chunk in live_chunks)
    on_topic_transcript = "\n\n".join(
        chunk["text"] for chunk in live_chunks if chunk.get("on_topic")
    )
    fallback_notes = _notes_with_live_flowchart(
        st.session_state.get("live_notes_final", ""),
        st.session_state.get("live_flowchart", ""),
    )
    lecture_id = st.session_state.get("live_saved_lecture_id")
    if lecture_id is None:
        lecture_id = db.save_lecture(
            {
                **metadata,
                "lecture_date": (
                    started_at.date().isoformat()
                    if started_at
                    else date.today().isoformat()
                ),
                "start_time": (
                    started_at.strftime("%H:%M")
                    if started_at
                    else datetime.now().strftime("%H:%M")
                ),
                "transcript": transcript,
                "chunks": live_chunks,
                "notes": fallback_notes,
                "notes_language": output_language,
                "quiz": [],
                "flashcards": [],
            }
        )
        st.session_state["live_saved_lecture_id"] = lecture_id

    errors = []
    updates = {}
    if not on_topic_transcript.strip():
        errors.append("No on-topic lecture speech was available for post-class materials.")
    else:
        try:
            final_notes = llm.make_notes(
                on_topic_transcript,
                output_language=output_language,
            )
            updates["notes"] = _notes_with_live_flowchart(
                final_notes,
                st.session_state.get("live_flowchart", ""),
            )
            updates["notes_language"] = output_language
        except Exception as error:
            errors.append(f"Final notes: {error}")

        try:
            updates["quiz"] = llm.make_quiz(
                on_topic_transcript,
                n=10,
                output_language=output_language,
            )
            updates["quiz_language"] = output_language
        except Exception as error:
            errors.append(f"Quiz: {error}")

        try:
            updates["flashcards"] = llm.make_flashcards(
                on_topic_transcript,
                n=10,
                output_language=output_language,
            )
            updates["flashcards_language"] = output_language
        except Exception as error:
            errors.append(f"Flashcards: {error}")

    resources = db.list_syllabus(metadata.get("subject", ""))
    syllabus_texts = _coverage_texts(resources, "Syllabus")
    pyq_texts = _coverage_texts(resources, "Previous Question Paper (PYQ)")
    if on_topic_transcript.strip():
        coverage_documents = [
            resource
            for resource in resources
            if resource["category"] in ("Syllabus", "Previous Question Paper (PYQ)")
        ]
        signature = _coverage_signature(on_topic_transcript, coverage_documents)
        try:
            updates["syllabus_coverage"] = llm.analyze_syllabus_coverage(
                on_topic_transcript,
                syllabus_texts,
                pyq_texts,
            )
            updates["coverage_signature"] = signature
        except Exception as error:
            errors.append(f"Syllabus and PYQ coverage report: {error}")
    if updates:
        db.update_lecture(lecture_id, **updates)
    return lecture_id, errors


@st.fragment(run_every="1s")
def _render_live_monitor(transcriber, context, topic: str, threshold: float, metadata: dict):
    live_chunks = st.session_state["live_filtered_chunks"]
    snapshot = transcriber.snapshot()
    capture_mode = st.session_state.get("live_capture_mode", "webrtc")
    context_playing = bool(context and context.state.playing)
    demo_streamer = st.session_state.get("live_demo_streamer")
    demo_snapshot = demo_streamer.snapshot() if demo_streamer else None
    if context_playing:
        st.session_state["live_was_playing"] = True
        if st.session_state["live_started_at"] is None:
            st.session_state["live_started_at"] = datetime.now()
    if demo_snapshot and demo_snapshot["running"]:
        st.session_state["live_was_playing"] = True
        if st.session_state["live_started_at"] is None:
            st.session_state["live_started_at"] = datetime.now()

    manual_diagram_update = st.button(
        "Update Diagram Now",
        key="update_live_diagram_now",
        disabled=not any(chunk.get("on_topic") for chunk in live_chunks),
    )
    if manual_diagram_update:
        st.session_state["live_diagram_update_requested"] = True

    count = st.session_state["live_filtered_count"]
    new_chunks = snapshot["chunks"][count:]
    if new_chunks:
        try:
            syllabus_text = st.session_state.get("live_syllabus_text", "")
            filtered_new = _filter_live_chunks(
                new_chunks,
                topic,
                threshold,
                syllabus_text=syllabus_text,
            )
            live_chunks.extend(filtered_new)
            st.session_state["live_filtered_count"] = len(snapshot["chunks"])

            new_on_topic = [c for c in filtered_new if c.get("on_topic")]
            for chunk in new_on_topic:
                note_index = st.session_state["live_note_next_index"]
                st.session_state["live_note_next_index"] = note_index + 1
                st.session_state["live_on_topic_count"] += 1
                st.session_state["live_note_jobs"][note_index] = {
                    "chunk": chunk,
                    "future": _live_llm_executor().submit(
                        llm.make_live_note_section,
                        chunk["text"],
                        topic,
                        syllabus_text=syllabus_text,
                        output_language=metadata.get("notes_language", "English"),
                    ),
                }
                if st.session_state["live_on_topic_count"] % 3 == 0:
                    st.session_state["live_diagram_update_requested"] = True
        except Exception as error:
            st.error(f"Could not update the live topic filter: {error}")

    for note_index, job in sorted(list(st.session_state["live_note_jobs"].items())):
        future = job["future"]
        if not future.done():
            continue
        try:
            result = future.result()
            note_section = result["note_section"]
            bullets = [line.strip() for line in note_section.splitlines() if line.strip()]
            if not 1 <= len(bullets) <= 3:
                raise ValueError("The live note update must contain one to three bullets.")
            st.session_state["live_note_results"][note_index] = {
                "chunk": job["chunk"],
                "bullets": bullets,
                "error": None,
            }
        except Exception as error:
            st.session_state["live_note_results"][note_index] = {
                "chunk": job["chunk"],
                "bullets": [],
                "error": f"Live note update: {error}",
            }
        del st.session_state["live_note_jobs"][note_index]

    while st.session_state["live_note_emit_index"] in st.session_state["live_note_results"]:
        note_index = st.session_state["live_note_emit_index"]
        result = st.session_state["live_note_results"].pop(note_index)
        st.session_state["live_note_emit_index"] = note_index + 1
        if result["error"]:
            st.session_state["live_generation_errors"].append(result["error"])
            continue
        chunk = result["chunk"]
        st.session_state["live_notes"].extend(result["bullets"])
        st.session_state["live_notes_buffer"].append(
            {
                "start": chunk["start"],
                "end": chunk["end"],
                "text": chunk["text"],
                "note_section": "\n".join(result["bullets"]),
            }
        )
        st.session_state["live_notes_final"] = "\n".join(st.session_state["live_notes"])

    latency = snapshot["last_latency_ms"]
    render_kpi_row(
        [
            {
                "label": "Elapsed",
                "value": _timestamp(snapshot["captured_seconds"]),
                "icon": "◷",
                "progress": min(1.0, snapshot["captured_seconds"] / 3600),
                "detail": "Live capture time",
            },
            {
                "label": "Transcribed batches",
                "value": len(live_chunks),
                "icon": "▤",
                "progress": min(1.0, len(live_chunks) / 20),
                "detail": "Recent topic-filtered segments",
            },
            {
                "label": "Last ASR latency",
                "value": f"{latency:.0f} ms" if latency is not None else "—",
                "icon": "↯",
                "progress": min(1.0, 10000 / max(1, latency)) if latency is not None else 0,
                "detail": "Speech recognition response",
            },
        ]
    )

    if live_chunks:
        for chunk in live_chunks[-12:]:
            render_transcript_card(
                _timestamp(chunk["start"]),
                chunk["text"],
                bool(chunk.get("on_topic")),
                chunk.get("score", 0),
            )
    elif not st.session_state["live_was_playing"]:
        st.info("Transcript chunks will appear here while the microphone is streaming.")

    live_note_sections = st.session_state.get("live_notes_buffer", [])
    if live_note_sections:
        with st.expander("📝 Live notes", expanded=True):
            for section in live_note_sections:
                st.markdown(
                    f'**{_timestamp(section["start"])}–{_timestamp(section["end"])}**'
                )
                st.markdown(section["note_section"])

    diagram_future = st.session_state.get("live_diagram_future")
    if diagram_future is not None and diagram_future.done():
        try:
            diagram_result = diagram_future.result()
            st.session_state["live_flowchart"] = diagram_result["flowchart"]
            st.session_state["live_syllabus_topics"] = list(
                dict.fromkeys(
                    st.session_state.get("live_syllabus_topics", [])
                    + diagram_result["syllabus_topics"]
                )
            )
            st.session_state["live_covered_syllabus_topics"] = list(
                dict.fromkeys(
                    st.session_state.get("live_covered_syllabus_topics", [])
                    + diagram_result["covered_syllabus_topics"]
                )
            )
        except Exception as error:
            st.session_state["live_generation_errors"].append(
                f"Live diagram update: {error}"
            )
        st.session_state["live_diagram_future"] = None

    if (
        st.session_state.get("live_diagram_update_requested")
        and st.session_state.get("live_diagram_future") is None
    ):
        on_topic_transcript = "\n\n".join(
            chunk["text"] for chunk in live_chunks if chunk.get("on_topic")
        )
        if on_topic_transcript:
            st.session_state["live_diagram_future"] = _live_llm_executor().submit(
                llm.make_live_diagram,
                on_topic_transcript,
                topic,
                st.session_state.get("live_flowchart", ""),
                st.session_state.get("live_syllabus_text", ""),
                output_language=metadata.get("notes_language", "English"),
            )
            st.session_state["live_diagram_update_requested"] = False

    if st.session_state.get("live_flowchart"):
        st.markdown("#### Live flowchart")
        _render_notes(f"```mermaid\n{st.session_state['live_flowchart']}\n```")
    elif st.session_state.get("live_diagram_future") is not None:
        st.caption("Updating the live diagram in the background…")

    syllabus_topics = st.session_state.get("live_syllabus_topics", [])
    covered_topics = st.session_state.get("live_covered_syllabus_topics", [])
    st.markdown("#### Syllabus coverage meter")
    if syllabus_topics:
        coverage_ratio = len(covered_topics) / len(syllabus_topics)
        st.progress(
            coverage_ratio,
            text=f"{len(covered_topics)} of {len(syllabus_topics)} relevant syllabus sub-topics detected",
        )
        if covered_topics:
            st.markdown("**Detected:** " + ", ".join(covered_topics))
        pending_topics = [
            item for item in syllabus_topics
            if item.casefold() not in {value.casefold() for value in covered_topics}
        ]
        if pending_topics:
            st.caption("Not detected yet: " + ", ".join(pending_topics))
    else:
        st.caption("Syllabus sub-topics will appear after the first on-topic transcription batch.")

    if st.session_state.get("live_input_error"):
        st.error(st.session_state["live_input_error"])
    if demo_snapshot and demo_snapshot["error"]:
        st.error(f"Demo media stream failed: {demo_snapshot['error']}")
    if snapshot["error"]:
        st.error(snapshot["error"])
    elif st.session_state.get("live_finish_requested") and not snapshot["finished"]:
        st.info("Finishing the current audio batch before saving the class…")
    elif context_playing:
        st.info(
            "Listening live; transcript and short notes update after each 30-second audio batch. "
            "Use **Stop & Finish Class** to finalize the lecture."
        )
    elif demo_snapshot and demo_snapshot["running"]:
        st.info(
            "Demo stream is playing at "
            f"{demo_snapshot['progress_seconds']:.1f} seconds of media. "
            "Notes and filtering update as each audio batch is transcribed."
        )
    elif demo_snapshot and demo_snapshot["finished"]:
        st.info("Demo audio ended. Click **Stop & Finish Class** to finalize and save the lecture.")
    elif capture_mode == "microphone" and not snapshot["finished"]:
        st.info("Record another microphone segment or finish and save the class.")
    elif capture_mode == "webrtc" and st.session_state["live_was_playing"]:
        st.info("The live audio buffer remains open. Use **Stop & Finish Class** when class is over.")
    elif st.session_state["live_was_playing"] and not snapshot["finished"]:
        st.info("Finishing the last audio batch…")
    elif snapshot["finished"]:
        st.success("Recording stopped. Review the transcript and finish saving the class.")
    else:
        st.caption("Select **START** on the microphone control to begin live transcription.")

    if st.session_state.get("live_generation_errors"):
        for error in st.session_state["live_generation_errors"][-3:]:
            st.warning(error)
    if st.session_state.get("live_post_save_errors"):
        st.error("The lecture was saved, but some post-class materials are incomplete:")
        for error in st.session_state["live_post_save_errors"]:
            st.write(f"- {error}")
        st.caption("Use the finish button again to retry the incomplete generation.")

    finish_requested = st.session_state.get("live_finish_requested", False)
    if finish_requested and snapshot["finished"]:
        st.session_state["live_finish_requested"] = False
        try:
            lecture_id, errors = _finish_live_class(live_chunks, metadata)
        except Exception as error:
            errors = [f"Could not save the lecture: {error}"]
            lecture_id = st.session_state.get("live_saved_lecture_id")
        st.session_state["live_post_save_errors"] = errors
        if errors:
            st.error("The class is saved where possible, but finishing encountered errors:")
            for error in errors:
                st.write(f"- {error}")
            if lecture_id is not None:
                st.caption(f"Saved lecture ID: {lecture_id}. Retry the finish button after resolving the issue.")
        else:
            st.session_state["selected_lecture_id"] = lecture_id
            _clear_live_session()
            _navigate_to("Study")
    elif st.button(
        "⏹ Stop & Finish Class",
        type="primary",
        key="finish_live_class",
        disabled=finish_requested or not live_chunks and snapshot["captured_seconds"] == 0,
    ):
        st.session_state["live_post_save_errors"] = []
        if snapshot["finished"]:
            st.session_state["live_finish_requested"] = True
        else:
            st.session_state["live_finish_requested"] = True
            if demo_streamer:
                demo_streamer.stop()
            transcriber.stop()
            st.info("Stopping capture and processing every queued audio batch…")
        st.rerun()

    if snapshot["finished"] and st.button("Discard and restart", key="discard_live_lecture"):
        _clear_live_session()
        st.rerun()


def _render_live_fallback(transcriber, topic: str, threshold: float, metadata: dict):
    capture_mode = st.session_state["live_capture_mode"]
    demo_streamer = st.session_state.get("live_demo_streamer")
    if (
        transcriber.snapshot()["captured_seconds"] == 0
        and demo_streamer is None
        and st.button("Reset capture mode", key="reset_live_capture_mode")
    ):
        _clear_live_session()
        st.rerun()

    if capture_mode == "microphone":
        audio_input = getattr(st, "audio_input", None)
        if not callable(audio_input):
            st.warning(
                "This Streamlit version does not provide browser audio recording. "
                "Use the Live Class Demo Stream option or upgrade Streamlit."
            )
        else:
            segment_index = st.session_state["live_audio_input_index"]
            recording = audio_input(
                "Record live lecture segment",
                sample_rate=16_000,
                key=f"live_audio_input_{segment_index}",
            )
            if recording is not None:
                audio_data = recording.getvalue()
                segment_hash = hashlib.sha256(audio_data).hexdigest()
                if segment_hash != st.session_state["live_last_audio_segment"]:
                    st.session_state["live_last_audio_segment"] = segment_hash
                    st.session_state["live_audio_input_index"] += 1
                    try:
                        from lecvyn.live import submit_audio_segment

                        submit_audio_segment(transcriber, audio_data)
                        st.session_state["live_was_playing"] = True
                        if st.session_state["live_started_at"] is None:
                            st.session_state["live_started_at"] = datetime.now()
                        st.session_state["live_input_error"] = ""
                        st.rerun()
                    except Exception as error:
                        st.session_state["live_input_error"] = (
                            f"Could not process the microphone segment: {error}"
                        )
        st.caption(
            "Each submitted recording is processed through the same pause detection, "
            "topic filtering, live notes, and diagram pipeline."
        )
    else:
        uploaded_media = st.file_uploader(
            "🎬 Live Class Demo Stream (from Audio/Video file)",
            type=["mp3", "wav", "m4a", "mp4", "webm", "ogg", "mpeg", "mpga"],
            key="live_demo_media",
        )
        if demo_streamer is None:
            if st.button(
                "Start demo stream",
                type="primary",
                disabled=uploaded_media is None,
                key="start_live_demo_stream",
            ):
                from lecvyn.live import LiveAudioFileStreamer

                try:
                    st.session_state["live_demo_streamer"] = LiveAudioFileStreamer(
                        uploaded_media.getvalue(),
                        Path(uploaded_media.name).suffix,
                        transcriber,
                    )
                    st.session_state["live_was_playing"] = True
                    st.session_state["live_started_at"] = datetime.now()
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not start the demo stream: {error}")
        else:
            demo_snapshot = demo_streamer.snapshot()
            if demo_snapshot["running"]:
                st.caption(
                    "The uploaded media is being played into the live pipeline at up to 4× speed."
                )
            elif demo_snapshot["finished"] and not demo_snapshot["error"]:
                st.success("Demo stream ended. Review the live transcript, then finish and save.")

    _render_live_monitor(transcriber, None, topic, threshold, metadata)


def page_live_class():
    try:
        from streamlit_webrtc import WebRtcMode, webrtc_streamer
    except ImportError:
        WebRtcMode = None
        webrtc_streamer = None

    from lecvyn.live import LiveTranscriber

    render_hero_header(
        "Live class",
        "Listen in 30-second audio batches and build timestamped notes as the class unfolds.",
        ["Live transcription", "On-topic filtering", "Short notes"],
    )
    recording_locked = "live_transcriber" in st.session_state
    topic = st.text_input("Topic being taught", key="live_topic", disabled=recording_locked)
    subject = st.selectbox(
        "Subject", SUBJECTS, key="live_subject", disabled=recording_locked
    )
    language = st.selectbox(
        "Language spoken", LANGUAGES, key="live_language", disabled=recording_locked
    )
    notes_language = st.selectbox(
        "Live notes language",
        llm.STUDY_OUTPUT_LANGUAGES,
        key="live_notes_language",
        disabled=recording_locked,
    )
    teacher = st.text_input("Teacher", key="live_teacher", disabled=recording_locked)
    threshold = st.slider(
        "Off-topic threshold",
        min_value=0.0,
        max_value=0.8,
        value=0.25,
        step=0.01,
        key="live_threshold",
        disabled=recording_locked,
    )
    if webrtc_streamer is None:
        if st.session_state.get("live_capture_mode") not in (None, "microphone", "demo"):
            st.session_state["live_capture_mode"] = "microphone"
        capture_mode = st.radio(
            "Live capture mode",
            options=["microphone", "demo"],
            format_func=lambda value: (
                "Record microphone segments"
                if value == "microphone"
                else "🎬 Live Class Demo Stream (from Audio/Video file)"
            ),
            key="live_capture_mode",
            disabled=recording_locked,
        )
    else:
        capture_mode = "webrtc"

    is_cloud_asr = config.ASR_BACKEND not in ("local", "local-multi")
    consent_text = (
        "I have permission to record this class and understand audio is sent to Groq for transcription."
        if is_cloud_asr
        else "I have permission to record this class and its audio will be transcribed on this device."
    )
    consent = st.checkbox(consent_text, key="live_consent")

    if is_cloud_asr and not config.GROQ_API_KEY:
        st.error("Groq speech recognition is selected, but GROQ_API_KEY is missing. Add it to `.env` first.")
        return
    if not topic.strip():
        st.info("Enter the lesson topic before starting the microphone.")
        return
    if not consent:
        st.info("Confirm class recording permission before starting the microphone.")
        return

    if "live_transcriber" not in st.session_state:
        st.session_state["live_transcriber"] = LiveTranscriber(
            LANG_CODE[language],
            topic,
            batch_seconds=30,
        )
        st.session_state["live_filtered_chunks"] = []
        st.session_state["live_filtered_count"] = 0
        st.session_state["live_started_at"] = None
        st.session_state["live_was_playing"] = False
        st.session_state["live_notes_buffer"] = []
        st.session_state["live_notes"] = []
        st.session_state["live_notes_final"] = ""
        st.session_state["live_flowchart"] = ""
        st.session_state["live_syllabus_text"] = _live_syllabus_text(subject)
        st.session_state["live_syllabus_topics"] = []
        st.session_state["live_covered_syllabus_topics"] = []
        st.session_state["live_generation_errors"] = []
        st.session_state["live_finish_requested"] = False
        st.session_state["live_saved_lecture_id"] = None
        st.session_state["live_post_save_errors"] = []
        st.session_state["live_audio_input_index"] = 0
        st.session_state["live_last_audio_segment"] = ""
        st.session_state["live_input_error"] = ""
        st.session_state["live_demo_streamer"] = None
        st.session_state["live_note_jobs"] = {}
        st.session_state["live_note_results"] = {}
        st.session_state["live_note_next_index"] = 0
        st.session_state["live_note_emit_index"] = 0
        st.session_state["live_on_topic_count"] = 0
        st.session_state["live_diagram_future"] = None
        st.session_state["live_diagram_update_requested"] = False

    st.session_state.setdefault("live_notes_buffer", [])
    st.session_state.setdefault("live_notes", [])
    st.session_state.setdefault("live_notes_final", "")
    st.session_state.setdefault("live_flowchart", "")
    st.session_state.setdefault("live_syllabus_text", _live_syllabus_text(subject))
    st.session_state.setdefault("live_syllabus_topics", [])
    st.session_state.setdefault("live_covered_syllabus_topics", [])
    st.session_state.setdefault("live_generation_errors", [])
    st.session_state.setdefault("live_finish_requested", False)
    st.session_state.setdefault("live_saved_lecture_id", None)
    st.session_state.setdefault("live_post_save_errors", [])
    if webrtc_streamer is not None:
        st.session_state.setdefault("live_capture_mode", "webrtc")
    else:
        st.session_state.setdefault("live_capture_mode", capture_mode)
    st.session_state.setdefault("live_audio_input_index", 0)
    st.session_state.setdefault("live_last_audio_segment", "")
    st.session_state.setdefault("live_input_error", "")
    st.session_state.setdefault("live_demo_streamer", None)
    st.session_state.setdefault("live_note_jobs", {})
    st.session_state.setdefault("live_note_results", {})
    st.session_state.setdefault("live_note_next_index", 0)
    st.session_state.setdefault("live_note_emit_index", 0)
    st.session_state.setdefault("live_on_topic_count", 0)
    st.session_state.setdefault("live_diagram_future", None)
    st.session_state.setdefault("live_diagram_update_requested", False)

    st.session_state["live_metadata"] = {
        "subject": subject,
        "topic": topic,
        "teacher": teacher,
        "language": language,
        "notes_language": notes_language,
    }
    transcriber = st.session_state["live_transcriber"]
    if webrtc_streamer is None:
        _render_live_fallback(
            transcriber,
            topic,
            threshold,
            st.session_state["live_metadata"],
        )
        return

    context = webrtc_streamer(
        key="lecvyn-live-audio",
        mode=WebRtcMode.SENDONLY,
        desired_playing_state=(
            False
            if st.session_state.get("live_finish_requested")
            else True
            if st.session_state.get("live_was_playing")
            else None
        ),
        audio_frame_callback=transcriber.audio_frame_callback,
        media_stream_constraints={"audio": True, "video": False},
        rtc_configuration={"iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]},
        async_processing=True,
    )
    _render_live_monitor(
        transcriber,
        context,
        topic,
        threshold,
        st.session_state["live_metadata"],
    )


def _extract_resource_text(filename: str, file_data: bytes) -> str:
    return extract_resource_text(filename, file_data)


def _resource_matches_search(document: dict, search_term: str) -> bool:
    if not search_term:
        return True
    searchable_text = " ".join(
        str(document.get(field, ""))
        for field in ("subject", "category", "title", "filename", "content", "topic", "notes")
    )
    return search_term in searchable_text.casefold()


def _render_resource_folder(
    documents: list[dict],
    empty_message: str,
    folder_key: str,
    search_active: bool,
):
    if not documents:
        st.info(empty_message)
        if st.button("Upload resources", key=f"upload_{folder_key}"):
            _navigate_to("Syllabus")
        return

    documents_by_subject = {}
    for document in documents:
        subject_name = document.get("subject") or "General"
        documents_by_subject.setdefault(subject_name, []).append(document)

    for subject_name, subject_documents in sorted(documents_by_subject.items()):
        with st.expander(
            f"📂 {subject_name} · {len(subject_documents)} item(s)",
            expanded=search_active or len(documents_by_subject) == 1,
        ):
            for document in subject_documents:
                document_id = document["id"]
                title = document.get("title") or document.get("filename") or "Untitled resource"
                display_name = document.get("filename") or title
                with st.container(border=True):
                    st.markdown(f"#### {title}")
                    st.caption(f'{display_name} · {document.get("category", "Study resource")}')
                    content = document.get("content", "")
                    if content:
                        preview = content[:320]
                        st.write(preview + ("…" if len(content) > 320 else ""))
                        with st.expander(f"Read full text · {document_id}"):
                            st.text(content)

                    stored_document = db.get_syllabus_document(document_id)
                    download_data = (
                        stored_document["file_data"]
                        if stored_document and stored_document["file_data"] is not None
                        else content.encode("utf-8")
                    )
                    download_name = display_name or f"{title}.txt"
                    mime = (
                        "application/pdf"
                        if download_name.lower().endswith(".pdf")
                        else "text/plain"
                    )
                    download_column, delete_column = st.columns([1, 1])
                    download_column.download_button(
                        "Download",
                        data=download_data,
                        file_name=download_name,
                        mime=mime,
                        key=f"{folder_key}_download_{document_id}",
                        use_container_width=True,
                    )
                    if delete_column.button(
                        "Delete",
                        key=f"{folder_key}_delete_{document_id}",
                        use_container_width=True,
                    ):
                        db.delete_syllabus(document_id)
                        st.rerun()


def _render_generated_note_folder(
    lectures: list[dict],
    empty_message: str,
    search_active: bool,
):
    if not lectures:
        st.info(empty_message)
        return

    notes_by_subject = {}
    for lecture in lectures:
        subject_name = lecture.get("subject") or "General"
        notes_by_subject.setdefault(subject_name, []).append(lecture)

    for subject_name, subject_lectures in sorted(notes_by_subject.items()):
        with st.expander(
            f"📂 {subject_name} · {len(subject_lectures)} lecture note(s)",
            expanded=search_active or len(notes_by_subject) == 1,
        ):
            for lecture in subject_lectures:
                lecture_id = lecture["id"]
                topic = lecture.get("topic") or "Lecture notes"
                language = lecture.get("notes_language", "English")
                with st.container(border=True):
                    st.markdown(f"#### {topic}")
                    st.caption(
                        f'AI-generated notes · {language} · '
                        f'{lecture.get("lecture_date") or "Date not set"}'
                    )
                    with st.expander(f"Read notes · {lecture_id}"):
                        _render_notes(lecture["notes"])
                    download_column, study_column = st.columns([1, 1])
                    download_column.download_button(
                        "Download notes",
                        data=lecture["notes"],
                        file_name=f"lecvyn_{lecture_id}_notes_{language.lower()}.md",
                        mime="text/markdown",
                        key=f"generated_notes_download_{lecture_id}",
                        use_container_width=True,
                    )
                    if study_column.button(
                        "Open lecture",
                        key=f"generated_notes_study_{lecture_id}",
                        use_container_width=True,
                    ):
                        st.session_state["selected_lecture_id"] = lecture_id
                        _navigate_to("Study")


def page_syllabus():
    render_hero_header(
        "Syllabus vault",
        "Add syllabi, class notes, or past question papers to your subject library.",
        ["Syllabus", "Class notes", "PYQ papers"],
    )
    with st.form("syllabus_form"):
        subject = st.selectbox("Subject", SUBJECTS, key="syllabus_subject")
        category = st.selectbox(
            "Choose a folder",
            db.SYLLABUS_CATEGORIES,
            format_func=lambda value: {
                "Syllabus": "📘 Syllabus",
                "Class Notes / PDF": "📝 Notes",
                "Previous Question Paper (PYQ)": "📄 PYQ Papers",
            }[value],
            key="syllabus_category",
        )
        title = st.text_input("Title for pasted text", placeholder="Unit 1 notes")
        content = st.text_area("Or paste notes / document text", height=160)
        uploaded_files = st.file_uploader(
            "Upload PDF or TXT documents",
            type=["pdf", "txt"],
            accept_multiple_files=True,
        )
        save = st.form_submit_button("Save resources")

    if save:
        saved_count = 0
        errors = []
        if not uploaded_files and not content.strip():
            errors.append("Paste text or select at least one PDF/TXT file.")

        if content.strip():
            if not title.strip():
                errors.append("Enter a title for the pasted text.")
            else:
                try:
                    db.save_syllabus(
                        subject,
                        title,
                        content,
                        category=category,
                        filename=f"{title.strip()}.txt",
                    )
                    saved_count += 1
                except Exception as error:
                    errors.append(f"Pasted text: {error}")

        for uploaded in uploaded_files or []:
            file_data = uploaded.getvalue()
            try:
                extracted_text = _extract_resource_text(uploaded.name, file_data)
                if not extracted_text:
                    raise ValueError("No readable text was found in the document.")
                db.save_syllabus(
                    subject,
                    Path(uploaded.name).stem,
                    extracted_text,
                    category=category,
                    filename=Path(uploaded.name).name,
                    file_data=file_data,
                )
                saved_count += 1
            except Exception as error:
                errors.append(f"{uploaded.name}: {error}")

        if saved_count:
            st.success(f"Saved {saved_count} resource(s).")
        for error in errors:
            st.error(error)
        if saved_count and not errors:
            if st.button("Open Data Manager library", key="open_resource_library"):
                _navigate_to("Data Manager")


def page_data_manager():
    render_hero_header(
        "My study library",
        "Browse your saved study materials, organized by subject and resource type.",
        ["Local library", "Search & download"],
    )
    lectures = db.list_lectures()
    resources = db.list_syllabus()
    generated_notes = [
        lecture
        for lecture in lectures
        if isinstance(lecture.get("notes"), str) and lecture["notes"].strip()
    ]
    syllabus_resources = [
        document for document in resources if document["category"] == "Syllabus"
    ]
    uploaded_notes = [
        document for document in resources if document["category"] == "Class Notes / PDF"
    ]
    pyq_resources = [
        document
        for document in resources
        if document["category"] == "Previous Question Paper (PYQ)"
    ]
    subject_names = {
        item.get("subject") or "General"
        for item in [*resources, *lectures]
    }

    st.markdown(
        "### 📂 Your materials, all in one place\n"
        "Browse syllabi, uploaded notes, AI-generated lecture notes, and previous papers."
    )
    if st.button("➕ Upload a resource", type="primary", key="library_upload"):
        _navigate_to("Syllabus")

    library_scale = max(
        1,
        len(subject_names),
        len(syllabus_resources),
        len(uploaded_notes) + len(generated_notes),
        len(pyq_resources),
        len(lectures),
    )
    render_kpi_row(
        [
            {
                "label": "Subjects",
                "value": len(subject_names),
                "icon": "◎",
                "progress": len(subject_names) / library_scale,
            },
            {
                "label": "Syllabus",
                "value": len(syllabus_resources),
                "icon": "📘",
                "progress": len(syllabus_resources) / library_scale,
            },
            {
                "label": "Notes",
                "value": len(uploaded_notes) + len(generated_notes),
                "icon": "📝",
                "progress": (len(uploaded_notes) + len(generated_notes)) / library_scale,
            },
            {
                "label": "PYQ papers",
                "value": len(pyq_resources),
                "icon": "📄",
                "progress": len(pyq_resources) / library_scale,
            },
            {
                "label": "Lectures",
                "value": len(lectures),
                "icon": "▶",
                "progress": len(lectures) / library_scale,
            },
        ]
    )

    search = st.text_input(
        "Search your library",
        placeholder="Search subjects, titles, file names, or document text",
        key="library_search",
    )
    search_term = search.strip().casefold()
    matching_resources = [
        document
        for document in resources
        if _resource_matches_search(document, search_term)
    ]
    matching_notes = [
        lecture
        for lecture in generated_notes
        if _resource_matches_search(lecture, search_term)
    ]
    syllabus_tab, notes_tab, pyq_tab = st.tabs(
        ["📘 Syllabus", "📝 Notes", "📄 PYQ Papers"]
    )
    with syllabus_tab:
        _render_resource_folder(
            [
                document
                for document in matching_resources
                if document["category"] == "Syllabus"
            ],
            "No syllabi found. Upload a syllabus to start this folder.",
            "syllabus",
            bool(search_term),
        )
    with notes_tab:
        uploaded_notes_tab, generated_notes_tab = st.tabs(
            ["Uploaded notes", "Generated lecture notes"]
        )
        with uploaded_notes_tab:
            _render_resource_folder(
                [
                    document
                    for document in matching_resources
                    if document["category"] == "Class Notes / PDF"
                ],
                "No uploaded notes found. Add PDFs, TXT files, or paste notes.",
                "notes",
                bool(search_term),
            )
        with generated_notes_tab:
            _render_generated_note_folder(
                matching_notes,
                "No generated lecture notes found yet. Create notes from a saved lecture in Study.",
                bool(search_term),
            )
    with pyq_tab:
        _render_resource_folder(
            [
                document
                for document in matching_resources
                if document["category"] == "Previous Question Paper (PYQ)"
            ],
            "No previous question papers found. Upload a PYQ to start this folder.",
            "pyq",
            bool(search_term),
        )

    st.caption("Library items are saved locally in the project database.")
    with st.expander("⚙️ Backup and data management"):
        st.caption("Export a copy of your lecture and resource records, or delete local data.")
        export = {
            "lectures": lectures,
            "syllabus": resources,
        }
        st.download_button(
            "Export all data (JSON)",
            json.dumps(export, ensure_ascii=False, indent=2),
            file_name="lecvyn_data_export.json",
            mime="application/json",
        )
        st.warning("Deleting all data permanently removes every saved lecture and resource.")
        confirmed = st.checkbox("I understand and want to delete all local data.")
        if st.button("Delete all data"):
            if confirmed:
                db.clear_all_data()
                st.session_state.pop("selected_lecture_id", None)
                st.success("All local data deleted.")
                st.rerun()
            else:
                st.error("Confirm the deletion first.")


with st.sidebar:
    with st.container(key="sidebar_brand"):
        brand_icon, brand_text = st.columns([0.82, 2.18], vertical_alignment="center")
        with brand_icon:
            st.image(str(APP_ICON), width=58)
        with brand_text:
            st.markdown(
                """
                <div class="lec-sidebar-brand">
                    <strong class="lec-sidebar-brand-name">LECVYN</strong>
                    <small>AI Lecture Assistant</small>
                </div>
                """,
                unsafe_allow_html=True,
            )
    st.divider()
    if "navigation" not in st.session_state:
        st.session_state["navigation"] = "Home"
    st.session_state["navigation"] = NAVIGATION_ALIASES.get(
        st.session_state["navigation"],
        st.session_state["navigation"],
    )
    page = st.session_state["navigation"]
    st.markdown('<div class="lec-nav-section">WORKSPACE</div>', unsafe_allow_html=True)
    for nav_page in PAGES[:5]:
        if st.button(
            NAV_LABELS[nav_page],
            key=f"nav_{nav_page.lower().replace(' ', '_')}",
            use_container_width=True,
            type="primary" if page == nav_page else "secondary",
        ):
            st.session_state["navigation"] = nav_page
            st.rerun()
    st.markdown('<div class="lec-nav-section">LIVE &amp; VAULT</div>', unsafe_allow_html=True)
    for nav_page in PAGES[5:]:
        if st.button(
            NAV_LABELS[nav_page],
            key=f"nav_{nav_page.lower().replace(' ', '_')}",
            use_container_width=True,
            type="primary" if page == nav_page else "secondary",
        ):
            st.session_state["navigation"] = nav_page
            st.rerun()
    st.divider()
    st.toggle(
        "Dark mode",
        key="dark_mode",
        help="Switch between comfortable light and dark appearance.",
    )

if page == "Home":
    page_home()
elif page == "Lectures":
    page_lectures()
elif page == "Study":
    page_study()
elif page == "Add lecture":
    page_add_lecture()
elif page == "Ask AI":
    page_ask_ai()
elif page == "Live class":
    page_live_class()
elif page == "Syllabus":
    page_syllabus()
else:
    page_data_manager()
