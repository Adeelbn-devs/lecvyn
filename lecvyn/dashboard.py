"""Dashboard insights for lectures."""
import streamlit as st
import pandas as pd

from lecvyn.ui import render_hero_header, render_kpi_row, render_transcript_card


def render_insights(chunks, threshold: float = 0.25):
    """Render insights about the lecture chunks."""
    if not chunks:
        st.info("No chunks to show.")
        return

    render_hero_header(
        "Lecture insights",
        f"Topic relevance overview · filter threshold {threshold:.2f}",
        ["Transcript analysis"],
    )
    on_topic = sum(1 for c in chunks if c.get("on_topic"))
    avg_score = sum(c.get("score", 0) for c in chunks) / len(chunks) if chunks else 0
    total = len(chunks)
    render_kpi_row(
        [
            {"label": "Total chunks", "value": total, "icon": "▤", "progress": 1},
            {"label": "On-topic", "value": on_topic, "icon": "✓", "progress": on_topic / total},
            {"label": "Off-topic", "value": total - on_topic, "icon": "◇", "progress": (total - on_topic) / total},
            {"label": "Average score", "value": f"{avg_score:.2f}", "icon": "✦", "progress": avg_score},
        ]
    )

    scores = [c.get("score", 0) for c in chunks]
    if scores:
        with st.container(border=True, key="insights_distribution"):
            st.subheader("Relevance distribution")
            df = pd.DataFrame({"Score": scores})
            st.bar_chart(df, width="stretch", color="#3D52A0")

    with st.expander("Transcript segments", expanded=False):
        for index, chunk in enumerate(chunks, 1):
            start = chunk.get("start", 0)
            timestamp = f"{int(max(0, float(start)) // 60):02d}:{int(max(0, float(start)) % 60):02d}"
            text = chunk.get("text", "")
            render_transcript_card(
                f"Chunk {index} · {timestamp}",
                text,
                bool(chunk.get("on_topic")),
                chunk.get("score", 0),
            )