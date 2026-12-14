"""Reusable Streamlit UI components for LECVYN."""

import base64
import html
import math
from pathlib import Path

import streamlit as st


def _navigation_icon_css():
    """Load supplied PNG icons into the unified sidebar button styles."""
    assets = Path(__file__).resolve().parents[1] / "assets"
    icons = {
        "home": "nav-home.png",
        "lectures": "nav-lectures.png",
        "study": "nav-study.png",
        "add_lecture": "nav-add-lecture.png",
        "ask_ai": "nav-ask-ai.png",
        "live_class": "nav-live-class.png",
        "syllabus": "nav-syllabus.png",
        "data_manager": "nav-data-manager.png",
    }
    rules = []
    for key, filename in icons.items():
        icon_path = assets / filename
        image_data = base64.b64encode(icon_path.read_bytes()).decode("ascii")
        rules.append(
            f"""
            [class*="st-key-nav_{key}"] .stButton > button::before {{
                content: "";
                position: absolute;
                left: 13px;
                top: 50%;
                width: 28px;
                height: 28px;
                transform: translateY(-50%);
                background: url("data:image/png;base64,{image_data}") center / contain no-repeat;
                filter: drop-shadow(0 2px 3px rgba(10, 20, 45, .32));
                pointer-events: none;
            }}
            """
        )
    return "\n".join(rules)


def inject_global_css(active_page: str = "Home", dark_mode: bool = False):
    """Apply the architectural periwinkle Pixel Intensity theme."""
    navigation_icon_css = _navigation_icon_css()
    page = active_page.lower()
    if dark_mode:
        if "lecture" in page or "add" in page:
            page_start, page_end = "#1E293B", "#263653"
        elif "study" in page:
            page_start, page_end = "#172033", "#283653"
        elif "ask" in page or "syllabus" in page:
            page_start, page_end = "#202B46", "#303F68"
        elif "live" in page or "data" in page:
            page_start, page_end = "#111827", "#1C2756"
        else:
            page_start, page_end = "#1B2335", "#293957"
    elif "lecture" in page or "add" in page:
        page_start, page_end = "#E3E8F7", "#CFD8F0"
    elif "study" in page:
        page_start, page_end = "#D5DEF2", "#BFCBE8"
    elif "ask" in page or "syllabus" in page:
        page_start, page_end = "#8697C4", "#5B73C4"
    elif "live" in page or "data" in page:
        page_start, page_end = "#E3E8F7", "#D5DEF2"
    else:
        page_start, page_end = "#EDE8F5", "#E0E5F5"
    studio_mode = dark_mode
    dark_surface_mode = dark_mode
    app_text = "#F8FAFC" if dark_surface_mode else "#141B38"
    app_muted = "#CBD5E1" if dark_surface_mode else "#334155"
    accent_ink = "#AFC7FF" if dark_surface_mode else "#3D52A0"
    alert_ink = "#FFB4C4" if dark_surface_mode else "#8F2947"
    secondary_button_text = "#FFFFFF" if dark_surface_mode else "#141B38"
    hero_title_size = "2.6rem" if page == "home" else "2.3rem"
    card_text = "#F8FAFC" if dark_surface_mode else "#141B38"
    card_background = (
        "linear-gradient(155deg, rgba(35,47,70,.96), rgba(22,30,46,.96))"
        if dark_surface_mode
        else "linear-gradient(155deg, rgba(255,255,255,.92) 0%, rgba(237,232,245,.85) 100%)"
    )
    card_border = "rgba(173,187,218,.34)" if dark_surface_mode else "rgba(112,145,230,.28)"
    secondary_button_background = (
        "rgba(255,255,255,.12)" if dark_surface_mode else "#FFFFFF"
    )
    secondary_button_border = "#ADBBDA" if dark_surface_mode else "#3D52A0"
    dark_mode_css = ""
    if dark_mode:
        dark_mode_css = f"""
        :root {{
            color-scheme: dark;
            --lec-text: #F8FAFC;
            --lec-muted: #CBD5E1;
            --lec-page-start: {page_start};
            --lec-page-end: {page_end};
            --lec-card: {card_background};
            --lec-card-text: #F8FAFC;
            --lec-accent-ink: #AFC7FF;
            --lec-alert-ink: #FFB4C4;
            --lec-border: {card_border};
            --lec-shadow: 0 12px 30px rgba(5,10,20,.36), 0 2px 6px rgba(5,10,20,.24);
        }}
        [data-testid="stAppViewContainer"] {{
            color: #F8FAFC !important;
            background-image:
                radial-gradient(ellipse at 18% 0%, rgba(173,187,218,.12), transparent 34rem),
                linear-gradient(145deg, var(--lec-page-start), var(--lec-page-end)) !important;
        }}
        [data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"],
        [data-testid="stAppViewContainer"] [data-testid="stCaption"],
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"],
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] p,
        [data-testid="stAppViewContainer"] label,
        main p, main li {{ color: #F8FAFC !important; }}
        .lec-home-title, .lec-home-subtitle, .lec-home-summary,
        .lec-home-summary-item, .lec-home-summary-item strong,
        .lec-home-summary-title, .lec-subject-tag {{
            color: #F8FAFC !important;
        }}
        .lec-home-summary, .lec-home-summary-item, .lec-subject-tag {{
            background: rgba(30,41,59,.82) !important;
            border-color: rgba(173,187,218,.34) !important;
        }}
        .lec-home-eyebrow, .lec-home-summary-title,
        .lec-home-summary-item strong {{ color: #C7D2FE !important; }}
        .lecvyn-hero-title {{
            background: linear-gradient(135deg, #FFFFFF 0%, #C7D2FE 62%, #8FB2FF 100%) !important;
            -webkit-background-clip: text !important;
            background-clip: text !important;
            -webkit-text-fill-color: transparent !important;
        }}
        .lec-hero, .lec-kpi, .lec-coverage-group, .lec-transcript,
        [data-testid="stChatMessage"], [data-testid="stMetric"],
        [data-testid="stVerticalBlock"] > [style*="border: 1px solid"] {{
            color: #F8FAFC !important;
            background: var(--lec-card) !important;
            border-color: var(--lec-border) !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.12), var(--lec-shadow) !important;
        }}
        .lec-hero h1, .lec-hero p, .lec-transcript-text,
        .lec-coverage-group ul, [data-testid="stMetricValue"] {{
            color: #F8FAFC !important;
        }}
        .lec-hero p, .lec-kpi-label, .lec-kpi-detail,
        .lec-transcript-meta, [data-testid="stMetricLabel"] {{
            color: #CBD5E1 !important;
        }}
        .stTextInput input, .stTextArea textarea,
        [data-baseweb="select"] > div, [data-testid="stFileUploader"] section,
        [data-testid="stDataFrame"] {{
            color: #F8FAFC !important;
            background: rgba(17,24,39,.88) !important;
            border-color: rgba(173,187,218,.34) !important;
        }}
        [data-baseweb="select"] *, [data-testid="stFileUploader"] *,
        [data-testid="stDataFrame"] * {{ color: #F8FAFC !important; }}
        [data-testid="stRadio"] [role="radiogroup"] label {{
            color: #E2E8F0 !important;
            background: rgba(17,24,39,.72) !important;
            border-color: rgba(173,187,218,.3) !important;
        }}
        [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked),
        [data-testid="stRadio"] [role="radiogroup"] [aria-checked="true"] {{
            color: #FFFFFF !important;
            background: #3D52A0 !important;
            border-color: #8FB2FF !important;
        }}
        [data-testid="stAlert"], [role="alert"], [data-baseweb="notification"] {{
            color: #F8FAFC !important;
            background: #27354D !important;
            border: 1px solid rgba(173,187,218,.34) !important;
        }}
        div[data-testid="stAlert"] > div,
        div[data-testid="stAlert"] > div > div {{
            color: #F8FAFC !important;
            background: #27354D !important;
            border-color: rgba(173,187,218,.34) !important;
        }}
        [data-testid="stAlert"] *, [role="alert"] *,
        [data-baseweb="notification"] * {{
            color: #F8FAFC !important;
            background-color: transparent !important;
        }}
        main .stButton > button[kind="secondary"],
        main .stFormSubmitButton > button[kind="secondary"],
        main .stDownloadButton > button,
        main [data-testid="stBaseButton-secondary"] {{
            color: #F8FAFC !important;
            background: #28354B !important;
            border: 1px solid #7183A3 !important;
        }}
        main .stButton > button[kind="secondary"]:hover,
        main .stFormSubmitButton > button[kind="secondary"]:hover,
        main .stDownloadButton > button:hover,
        main [data-testid="stBaseButton-secondary"]:hover {{
            color: #FFFFFF !important;
            background: #3D52A0 !important;
            border-color: #AFC7FF !important;
        }}
        main .stButton > button[kind="primary"],
        main .stFormSubmitButton > button[kind="primary"],
        main [data-testid="stBaseButton-primary"] {{
            color: #FFFFFF !important;
            background: linear-gradient(135deg, #4B64B8, #7091E6) !important;
            border: 1px solid #AFC7FF !important;
            box-shadow: 0 5px 16px rgba(8,15,34,.34) !important;
        }}
        main .stButton > button[kind="primary"]:hover,
        main .stFormSubmitButton > button[kind="primary"]:hover,
        main [data-testid="stBaseButton-primary"]:hover {{
            background: #829DEB !important;
            border-color: #DCE5FF !important;
        }}
        [data-baseweb="menu"], [role="listbox"] {{
            color: #F8FAFC !important;
            background: #1E293B !important;
            border: 1px solid rgba(173,187,218,.34) !important;
        }}
        [data-baseweb="menu"] *, [role="listbox"] * {{
            color: #F8FAFC !important;
            background-color: transparent;
        }}
        [data-baseweb="menu"] [aria-selected="true"],
        [role="option"]:hover {{
            background: #3D52A0 !important;
        }}
        [data-testid="stExpander"] details {{
            background: rgba(30,41,59,.82) !important;
            border-color: rgba(173,187,218,.3) !important;
        }}
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary p {{
            color: #F8FAFC !important;
        }}
        a {{ color: #AFC7FF !important; }}
        """

    st.markdown(
        '<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">',
        unsafe_allow_html=True,
    )
    st.html(
        f"""
        <svg aria-hidden="true" width="0" height="0" style="position:absolute">
            <filter id="lec-noise" x="0%" y="0%" width="100%" height="100%">
                <feTurbulence type="fractalNoise" baseFrequency="0.92" numOctaves="3" seed="12"/>
                <feColorMatrix type="saturate" values="0"/>
            </filter>
        </svg>
        <style>
        :root {{
            color-scheme: dark;
            --lec-charcoal: #5F6366;
            --lec-steel: #4D6D9A;
            --lec-sky: #86B3D1;
            --lec-mint: #99CED3;
            --lec-rose: #EDB5BF;
            --lec-deep: #1E2126;
            --lec-surface: #2B2E33;
            --lec-text: #F8FAFC;
            --lec-muted: #CBD5E1;
            --lec-page-start: {page_start};
            --lec-page-end: {page_end};
            --lec-border: rgba(153,206,211,.22);
        }}
        html, body, [class*="css"], button, input, textarea, select {{
            font-family: 'Inter', 'Segoe UI', system-ui, sans-serif !important;
        }}
        [data-testid="stAppViewContainer"] {{
            background: linear-gradient(145deg, var(--lec-page-start), var(--lec-page-end)) !important;
        }}
        [data-testid="stAppViewContainer"] {{
            position: relative;
            background-image:
                radial-gradient(circle at 82% 8%, rgba(134,179,209,.10), transparent 28rem),
                linear-gradient(145deg, var(--lec-page-start), var(--lec-page-end));
        }}
        [data-testid="stAppViewContainer"]::before {{
            content: "";
            position: fixed;
            inset: 0;
            z-index: 9999;
            pointer-events: none;
            opacity: .035;
            mix-blend-mode: overlay;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180' viewBox='0 0 180 180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.82' numOctaves='3' seed='12' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.5'/%3E%3C/svg%3E");
        }}
        header[data-testid="stHeader"] {{
            background: transparent !important;
            box-shadow: none !important;
        }}
        #MainMenu, footer {{
            visibility: hidden;
            height: 0;
        }}
        .block-container {{
            max-width: 1440px;
            padding-top: 2rem;
            padding-bottom: 4rem;
        }}
        [data-testid="stSidebar"] {{
            background: #1D222B !important;
            border-right: 1px solid rgba(153,206,211,.18);
            box-shadow: 10px 0 32px rgba(15,18,22,.22);
        }}
        [data-testid="stSidebar"] * {{ color: var(--lec-text); }}
        [data-testid="stSidebar"] [data-testid="stCaption"],
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
            color: #CBD5E1 !important;
        }}
        [data-testid="stSidebar"] .stButton > button {{
            box-sizing: border-box;
            position: relative;
            width: 100%;
            min-height: 44px;
            justify-content: flex-start !important;
            gap: 10px !important;
            padding: 10px 14px 10px 52px !important;
            color: #F8FAFC !important;
            text-align: left !important;
            white-space: normal;
            background: rgba(43,46,51,.55) !important;
            border: 1px solid rgba(153,206,211,.14) !important;
            border-left: 3px solid transparent !important;
            border-radius: 10px !important;
        }}
        [data-testid="stSidebar"] .stButton > button > div {{
            width: 100%;
            justify-content: flex-start !important;
        }}
        [data-testid="stSidebar"] .stButton > button p {{
            width: 100%;
            margin: 0;
            color: inherit !important;
            text-align: left !important;
        }}
        {navigation_icon_css}
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            color: #FFFFFF !important;
            font-weight: 800 !important;
            background: linear-gradient(135deg, #4D6D9A 0%, #86B3D1 100%) !important;
            border: 1px solid rgba(255,255,255,.28) !important;
            border-left: 3px solid #99CED3 !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.18), 0 8px 20px rgba(15,18,22,.3) !important;
        }}
        [data-testid="stSidebar"] .stButton > button:hover {{
            border-color: #99CED3 !important;
            background: rgba(77,109,154,.5) !important;
        }}
        .lec-provider-status {{
            display: flex;
            flex-wrap: wrap;
            gap: .38rem;
            margin: .35rem 0 .65rem;
        }}
        .lec-provider-pill {{
            display: inline-flex;
            align-items: center;
            padding: .2rem .48rem;
            color: #FFFFFF;
            background: rgba(77,109,154,.34);
            border: 1px solid rgba(153,206,211,.30);
            border-radius: 999px;
            font-size: .73rem;
            font-weight: 700;
            line-height: 1.35;
        }}
        [data-testid="stSidebar"] [data-testid="stCaption"] {{
            color: #CBD5E1 !important;
            font-size: .76rem;
            line-height: 1.5;
            overflow-wrap: anywhere;
        }}
        .lec-brand {{
            position: relative;
            padding: .25rem 0 .55rem;
        }}
        .lec-brand::before {{
            content: "";
            position: absolute;
            left: 0;
            right: 0;
            top: -12px;
            height: 4px;
            background: linear-gradient(90deg, #4D6D9A 0%, #99CED3 30%, #86B3D1 60%, #EDB5BF 85%, #5F6366 100%);
        }}
        [data-testid="stVerticalBlock"] > [style*="border: 1px solid"],
        [data-testid="stChatMessage"], [data-testid="stFileUploader"] section {{
            background: rgba(24, 29, 38, 0.84) !important;
            backdrop-filter: blur(14px);
            border: 1px solid rgba(153, 206, 211, 0.25) !important;
            border-radius: 14px !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.12), 0 12px 32px rgba(15,18,22,.35) !important;
        }}
        h1, h2, h3 {{
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            letter-spacing: -.035em;
        }}
        h1 {{ font-weight: 800 !important; }}
        h1, h2, h3 {{ color: #FFFFFF !important; }}
        [data-testid="stMetric"], .lec-kpi, .lec-coverage-group, .lec-transcript {{
            background: rgba(24, 29, 38, 0.84);
            backdrop-filter: blur(14px);
            border: 1px solid rgba(153, 206, 211, 0.25);
            box-shadow: inset 0 1px 0 rgba(255,255,255,.12), 0 12px 32px rgba(15,18,22,.35);
        }}
        [data-testid="stMetricLabel"], .lec-kpi-label, .lec-kpi-detail {{
            color: var(--lec-muted) !important;
        }}
        [data-testid="stMetricValue"], .lec-kpi-value {{
            font-family: 'Plus Jakarta Sans', sans-serif;
            color: var(--lec-text) !important;
            font-weight: 800 !important;
        }}
        .stButton > button, .stFormSubmitButton > button, [data-testid="stDownloadButton"] button {{
            border-radius: 10px !important;
            border: 1px solid rgba(153,206,211,.22) !important;
            font-weight: 700 !important;
            background: rgba(43,46,51,.86) !important;
            transition: transform .16s ease, box-shadow .16s ease, border-color .16s ease !important;
        }}
        .stButton > button:hover, .stFormSubmitButton > button:hover,
        [data-testid="stDownloadButton"] button:hover {{
            transform: translateY(-1px);
            border-color: var(--lec-mint) !important;
            box-shadow: 0 8px 24px rgba(153,206,211,.18);
        }}
        .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {{
            color: #fff !important;
            background: linear-gradient(120deg, #4D6D9A, #86B3D1) !important;
            border-color: rgba(153,206,211,.48) !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.18), 0 8px 22px rgba(77,109,154,.28) !important;
        }}
        [class*="st-key-home_open_"] .stButton > button,
        [class*="st-key-open_"] .stButton > button {{
            color: #FFFFFF !important;
            background: #4D6D9A !important;
            border: 1px solid rgba(134,179,209,.42) !important;
            border-radius: 999px !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.14), 0 6px 16px rgba(15,18,22,.25);
        }}
        [class*="st-key-home_open_"] .stButton > button:hover,
        [class*="st-key-open_"] .stButton > button:hover {{
            border-color: #99CED3 !important;
            box-shadow: 0 0 0 1px #99CED3, 0 8px 20px rgba(153,206,211,.18);
        }}
        [data-testid="stTabs"] button {{ font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 700 !important; }}
        [data-testid="stTabs"] button[aria-selected="true"] {{
            color: var(--lec-mint) !important;
            border-bottom-color: var(--lec-mint) !important;
        }}
        .stTextInput input, .stTextArea textarea,
        [data-baseweb="select"] > div, [data-testid="stFileUploader"] section {{
            border: 1px solid rgba(153,206,211,.22) !important;
            border-radius: 12px !important;
            background: rgba(30,33,38,.72) !important;
        }}
        .lec-hero {{
            position: relative;
            overflow: hidden;
            margin: 0 0 1.5rem;
            padding: clamp(1.5rem, 4vw, 2.6rem);
            border: 1px solid rgba(153,206,211,.25);
            border-radius: 14px;
            background:
                linear-gradient(145deg, rgba(24, 29, 38, 0.84), rgba(24, 29, 38, 0.84)),
                linear-gradient(125deg, var(--lec-page-start), var(--lec-page-end));
            box-shadow: inset 0 1px 0 rgba(255,255,255,.14), 0 18px 48px rgba(15,18,22,.35);
        }}
        .lec-hero::before {{
            content: "";
            position: absolute;
            left: 0;
            right: 0;
            top: 0;
            height: 4px;
            background: linear-gradient(90deg, #4D6D9A 0%, #99CED3 30%, #86B3D1 60%, #EDB5BF 85%, #5F6366 100%);
        }}
        .lec-hero h1 {{
            margin: 0;
            color: var(--lec-text);
            font-size: clamp(1.9rem, 4vw, 3rem);
            line-height: 1.12;
        }}
        .lec-hero p {{ margin: .65rem 0 0; color: var(--lec-muted); font-size: 1.02rem; }}
        .lec-badges {{ display: flex; flex-wrap: wrap; gap: .5rem; margin-top: 1rem; }}
        .lec-badge {{
            display: inline-flex;
            align-items: center;
            padding: .32rem .72rem;
            color: var(--lec-text);
            background: rgba(77,109,154,.32);
            border: 1px solid rgba(134,179,209,.42);
            border-radius: 999px;
            font-size: .78rem;
            font-weight: 700;
        }}
        .lec-kpi-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: .9rem; margin: 1rem 0 1.6rem; }}
        .lec-kpi {{
            position: relative;
            overflow: hidden;
            min-width: 0;
            padding: 1rem 1.1rem;
            border-radius: 14px;
            backdrop-filter: blur(16px);
        }}
        .lec-kpi::before {{
            content: "";
            position: absolute;
            inset: 0 0 auto;
            height: 4px;
            background: linear-gradient(90deg, #4D6D9A 0%, #99CED3 30%, #86B3D1 60%, #EDB5BF 85%, #5F6366 100%);
        }}
        .lec-kpi-top {{ display: flex; align-items: center; justify-content: space-between; gap: .75rem; }}
        .lec-kpi-label {{ font-size: .78rem; font-weight: 700; letter-spacing: .045em; text-transform: uppercase; }}
        .lec-kpi-icon {{ color: var(--lec-mint); font-size: 1.1rem; }}
        .lec-kpi-value {{ margin: .45rem 0 .72rem; font-size: 1.7rem; line-height: 1.1; overflow-wrap: anywhere; }}
        .lec-progress {{ height: 5px; overflow: hidden; border-radius: 9px; background: rgba(95,99,102,.28); }}
        .lec-progress-fill {{ height: 100%; border-radius: inherit; background: var(--lec-mint); box-shadow: 0 0 8px rgba(153,206,211,.42); }}
        .lec-kpi-detail {{ margin-top: .55rem; font-size: .78rem; }}
        .lec-transcript {{
            margin: .55rem 0;
            padding: .95rem 1rem;
            border-left: 3px solid var(--lec-mint);
            border-radius: 14px;
        }}
        .lec-transcript.is-filtered {{ border-left-color: var(--lec-rose); }}
        .lec-transcript-meta {{ display: flex; flex-wrap: wrap; align-items: center; gap: .55rem; margin-bottom: .45rem; color: var(--lec-muted); font: 500 .78rem 'JetBrains Mono', monospace; }}
        .lec-transcript-state {{ display: inline-flex; padding: .18rem .55rem; color: #99CED3; background: rgba(153,206,211,.12); border: 1px solid rgba(153,206,211,.28); border-radius: 999px; font-weight: 700; }}
        .lec-transcript.is-filtered .lec-transcript-state {{ color: #EDB5BF; background: rgba(237,181,191,.12); border-color: rgba(237,181,191,.30); }}
        .lec-transcript-text {{ color: #FFFFFF; white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.6; }}
        .lec-status-pill {{ display: inline-flex; align-items: center; padding: .18rem .58rem; border: 1px solid transparent; border-radius: 999px; font-size: .76rem; font-weight: 700; }}
        .lec-status-pill.is-positive {{ color: #99CED3; background: rgba(153,206,211,.12); border-color: rgba(153,206,211,.28); }}
        .lec-status-pill.is-sample, .lec-status-pill.is-alert {{ color: #EDB5BF; background: rgba(237,181,191,.12); border-color: rgba(237,181,191,.30); }}
        .lec-coverage-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: .8rem; margin: .7rem 0; }}
        .lec-coverage-group {{ padding: .9rem; border-radius: 14px; }}
        .lec-coverage-title {{ margin-bottom: .55rem; color: var(--lec-mint); font: 800 .82rem 'Plus Jakarta Sans', sans-serif; }}
        .lec-coverage-group ul {{ margin: 0; padding-left: 1.1rem; color: var(--lec-text); font-size: .9rem; }}
        .lec-coverage-group li + li {{ margin-top: .35rem; }}
        ::-webkit-scrollbar {{ width: 8px; height: 8px; }}
        ::-webkit-scrollbar-track {{ background: var(--lec-deep); }}
        ::-webkit-scrollbar-thumb {{ background: #4D6D9A; border-radius: 8px; }}
        ::-webkit-scrollbar-thumb:hover {{ background: #86B3D1; }}

        :root {{
            color-scheme: {"dark" if dark_surface_mode else "light"};
            --lec-canvas: #EDE8F5;
            --lec-plinth: #ADBBDA;
            --lec-mist: #DCE2F2;
            --lec-slate: #8697C4;
            --lec-periwinkle: #7091E6;
            --lec-cobalt: #3D52A0;
            --lec-ink: #141B38;
            --lec-charcoal: #475569;
            --lec-mint: #7091E6;
            --lec-rose: #FF6B8B;
            --lec-text: {app_text};
            --lec-muted: {app_muted};
            --lec-page-start: {page_start};
            --lec-page-end: {page_end};
            --lec-card: {card_background};
            --lec-card-text: {card_text};
            --lec-accent-ink: {accent_ink};
            --lec-alert-ink: {alert_ink};
            --lec-border: {card_border};
            --lec-shadow: {"0 12px 30px rgba(20,29,68,.24), 0 2px 6px rgba(20,29,68,.14)" if studio_mode else "0 10px 28px rgba(61,82,160,.10), 0 2px 6px rgba(61,82,160,.06)"};
        }}
        [data-testid="stAppViewContainer"] {{
            color: var(--lec-text);
            background-image:
                radial-gradient(ellipse at 18% 0%, rgba(255,255,255,.58), transparent 34rem),
                linear-gradient(145deg, var(--lec-page-start), var(--lec-page-end)) !important;
        }}
        [data-testid="stAppViewContainer"]::before {{ opacity: .025; }}
        header[data-testid="stHeader"] {{ background: transparent !important; box-shadow: none !important; }}
        #MainMenu, footer {{ visibility: hidden; height: 0; }}
        h1, h2, h3 {{
            color: var(--lec-text) !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-weight: 800 !important;
            letter-spacing: -.03em !important;
        }}
        [data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"],
        [data-testid="stAppViewContainer"] [data-testid="stCaption"] {{
            color: var(--lec-text);
        }}
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"],
        [data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] p,
        [data-testid="stAppViewContainer"] label {{
            color: var(--lec-text) !important;
        }}
        [data-testid="stSidebar"] {{
            background: linear-gradient(180deg, #3D52A0 0%, #24326B 100%) !important;
            border-right: 1px solid rgba(237,232,245,.38) !important;
            box-shadow: 10px 0 32px rgba(20,27,56,.20) !important;
        }}
        [data-testid="stSidebar"] * {{ color: #FFFFFF; }}
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] [data-testid="stCaption"] {{ color: #FFFFFF !important; }}
        [data-testid="stSidebar"] [data-testid="stCaption"] {{ font-size: .76rem; line-height: 1.5; }}
        [data-testid="stSidebar"] .stButton > button {{
            box-sizing: border-box;
            width: 100%;
            min-height: 44px;
            justify-content: flex-start !important;
            gap: 10px !important;
            padding: 10px 14px !important;
            color: #FFFFFF !important;
            text-align: left !important;
            white-space: normal;
            background: rgba(28,39,86,.32) !important;
            border: 1px solid rgba(237,232,245,.16) !important;
            border-left: 3px solid transparent !important;
            border-radius: 12px !important;
            box-shadow: none !important;
        }}
        [data-testid="stSidebar"] .stButton > button > div {{
            width: 100%;
            justify-content: flex-start !important;
        }}
        [data-testid="stSidebar"] .stButton > button p {{
            width: 100%;
            margin: 0;
            color: inherit !important;
            text-align: left !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            color: #FFFFFF !important;
            background: #7091E6 !important;
            border: 1px solid rgba(255,255,255,.42) !important;
            border-left: 3px solid #EDE8F5 !important;
            font-weight: 800 !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.26), 0 0 18px rgba(112,145,230,.34) !important;
        }}
        [data-testid="stSidebar"] .stButton > button:hover {{
            background: #7091E6 !important;
            border-color: #EDE8F5 !important;
        }}
        .lec-brand::before {{
            background: linear-gradient(90deg, #3D52A0 0%, #7091E6 35%, #ADBBDA 70%, #EDE8F5 100%) !important;
        }}
        .lec-provider-status {{ display: flex; flex-wrap: wrap; gap: .38rem; margin: .5rem 0; }}
        .lec-provider-pill {{
            display: inline-flex;
            align-items: center;
            padding: .3rem .55rem;
            color: #FFFFFF !important;
            background: rgba(28,39,86,.44);
            border: 1px solid rgba(237,232,245,.3);
            border-radius: 999px;
            font-size: .73rem;
            font-weight: 700;
            line-height: 1.35;
        }}
        .lec-status-card {{
            margin-top: .55rem;
            padding: .8rem;
            color: #FFFFFF !important;
            background: rgba(28,39,86,.40);
            border: 1px solid rgba(237,232,245,.24);
            border-radius: 14px;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.12), 0 8px 20px rgba(20,27,56,.16);
        }}
        .lec-status-title {{ margin-bottom: .35rem; color: #FFFFFF !important; font: 700 .88rem 'Plus Jakarta Sans', sans-serif; }}
        .lec-status-detail {{ color: #EDE8F5 !important; font-size: .74rem; line-height: 1.5; }}
        [data-testid="stVerticalBlock"] > [style*="border: 1px solid"],
        [data-testid="stChatMessage"], [data-testid="stFileUploader"] section,
        [data-testid="stMetric"], .lec-kpi, .lec-coverage-group, .lec-transcript {{
            color: var(--lec-card-text) !important;
            background: var(--lec-card) !important;
            backdrop-filter: blur(14px);
            border: 1px solid var(--lec-border) !important;
            border-radius: 14px !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.92), var(--lec-shadow) !important;
        }}
        [data-testid="stVerticalBlock"] > [style*="border: 1px solid"] {{
            transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
        }}
        [data-testid="stVerticalBlock"] > [style*="border: 1px solid"]:hover {{
            transform: translateY(-2px);
            border-color: #7091E6 !important;
        }}
        .lec-hero, .lec-kpi, .lec-coverage-group, .lec-transcript,
        [data-testid="stChatMessage"], [data-testid="stMetric"] {{
            transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
        }}
        .lec-hero:hover, .lec-kpi:hover, .lec-coverage-group:hover,
        .lec-transcript:hover, [data-testid="stChatMessage"]:hover,
        [data-testid="stMetric"]:hover {{
            transform: translateY(-2px);
            border-color: #7091E6 !important;
        }}
        [data-testid="stMetricLabel"], .lec-kpi-label, .lec-kpi-detail,
        .lec-transcript-meta {{ color: var(--lec-muted) !important; }}
        [data-testid="stMetricValue"], .lec-kpi-value, .lec-transcript-text,
        .lec-coverage-group ul {{ color: var(--lec-card-text) !important; }}
        .lec-hero {{
            color: var(--lec-card-text) !important;
            background: var(--lec-card) !important;
            border: 1px solid var(--lec-border) !important;
            border-radius: 14px !important;
            box-shadow: inset 0 1px 0 #FFFFFF, var(--lec-shadow) !important;
        }}
        .lec-hero h1, .lec-hero p {{ color: var(--lec-card-text) !important; }}
        .lec-hero::before, .lec-kpi::before {{
            background: linear-gradient(90deg, #3D52A0 0%, #7091E6 35%, #ADBBDA 70%, #EDE8F5 100%) !important;
        }}
        .lec-hero::before {{ height: 4px !important; }}
        .lec-kpi {{ position: relative; overflow: hidden; }}
        .lec-kpi::before {{ content: ""; position: absolute; inset: 0 0 auto; height: 4px; }}
        .lec-kpi-icon, .lec-coverage-title {{ color: var(--lec-accent-ink) !important; }}
        .lec-progress-fill {{ background: linear-gradient(90deg, #3D52A0, #7091E6) !important; box-shadow: 0 0 8px rgba(112,145,230,.36); }}
        [data-testid="stProgressBar"] [role="progressbar"] > div {{
            background: linear-gradient(90deg, #3D52A0, #7091E6) !important;
        }}
        .lec-badge {{
            color: var(--lec-accent-ink) !important;
            background: rgba(220,226,242,.78) !important;
            border-color: rgba(112,145,230,.32) !important;
        }}
        .lec-transcript-state {{
            color: var(--lec-accent-ink) !important;
            background: rgba(112,145,230,.14) !important;
            border-color: rgba(112,145,230,.28) !important;
        }}
        .lec-transcript.is-filtered .lec-transcript-state {{
            color: var(--lec-alert-ink) !important;
            background: rgba(255,107,139,.14) !important;
            border-color: rgba(255,107,139,.30) !important;
        }}
        .lec-transcript {{ border-left-color: #7091E6 !important; }}
        .lec-transcript.is-filtered {{ border-left-color: #FF6B8B !important; }}
        .lec-status-pill.is-positive {{ color: var(--lec-accent-ink) !important; background: rgba(112,145,230,.12); border-color: rgba(112,145,230,.28); }}
        .lec-status-pill.is-sample, .lec-status-pill.is-alert {{ color: var(--lec-alert-ink) !important; background: rgba(255,107,139,.12); border-color: rgba(255,107,139,.30); }}
        .stButton > button, .stFormSubmitButton > button, [data-testid="stDownloadButton"] button {{
            color: #141B38 !important;
            background: rgba(255,255,255,.90) !important;
            border: 1px solid rgba(61,82,160,.22) !important;
            border-radius: 10px !important;
        }}
        .stButton > button:hover, .stFormSubmitButton > button:hover,
        [data-testid="stDownloadButton"] button:hover {{
            transform: translateY(-1px);
            border-color: #7091E6 !important;
            box-shadow: 0 8px 24px rgba(112,145,230,.20) !important;
        }}
        .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {{
            color: #FFFFFF !important;
            background: #3D52A0 !important;
            border-color: #3D52A0 !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.22), 0 8px 22px rgba(61,82,160,.24) !important;
        }}
        [class*="st-key-home_open_"] .stButton > button,
        [class*="st-key-open_"] .stButton > button {{
            color: #FFFFFF !important;
            background: #3D52A0 !important;
            border-radius: 999px !important;
        }}
        [class*="st-key-home_open_"] .stButton > button:hover,
        [class*="st-key-open_"] .stButton > button:hover {{ border-color: #7091E6 !important; }}
        [data-testid="stTabs"] button[aria-selected="true"] {{
            color: var(--lec-accent-ink) !important;
            border-bottom-color: #7091E6 !important;
        }}
        .stTextInput input, .stTextArea textarea, [data-baseweb="select"] > div,
        [data-testid="stFileUploader"] section {{
            color: #141B38 !important;
            background: rgba(255,255,255,.94) !important;
            border-color: rgba(112,145,230,.30) !important;
        }}
        main, main p, main li, main label, main [data-testid="stMarkdownContainer"] {{
            font-family: 'Inter', 'Segoe UI', system-ui, sans-serif !important;
            font-size: .98rem !important;
            font-weight: 500 !important;
            line-height: 1.65 !important;
        }}
        main h1, .lec-hero h1 {{
            font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif !important;
            font-size: {hero_title_size} !important;
            font-weight: 800 !important;
            letter-spacing: -.03em !important;
            line-height: 1.12 !important;
        }}
        main h2, main h3 {{
            font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif !important;
            font-weight: 700 !important;
            letter-spacing: -.02em !important;
        }}
        main [data-testid="stMarkdownContainer"],
        main [data-testid="stMarkdownContainer"] p,
        main [data-testid="stMarkdownContainer"] li {{
            color: var(--lec-text) !important;
        }}
        .lec-hero p {{ font-size: 1rem !important; font-weight: 500 !important; line-height: 1.65 !important; }}
        .lec-kpi-value, [data-testid="stMetricValue"] {{
            font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif !important;
            font-size: 2.1rem !important;
            font-weight: 800 !important;
        }}
        .lec-badge, .lec-kpi-label, .lec-kpi-detail, .lec-transcript-meta,
        .lec-status-pill, .lec-provider-pill, .lec-subject-tag {{
            font-family: 'JetBrains Mono', 'Segoe UI', system-ui, monospace !important;
            font-size: .78rem !important;
            font-weight: 600 !important;
            letter-spacing: .045em;
            text-transform: uppercase;
        }}
        .stButton > button, .stFormSubmitButton > button,
        [data-testid="stDownloadButton"] button {{
            min-height: 2.6rem;
            padding: .55rem 1.2rem !important;
            color: {secondary_button_text} !important;
            background: {secondary_button_background} !important;
            border: 1.5px solid #3D52A0 !important;
            border-radius: 10px !important;
            font-family: 'Inter', 'Segoe UI', system-ui, sans-serif !important;
            font-size: .92rem !important;
            font-weight: 600 !important;
            line-height: 1.25 !important;
            transition: transform .16s ease, background .16s ease, color .16s ease, border-color .16s ease !important;
        }}
        .stButton > button p, .stButton > button span,
        .stFormSubmitButton > button p, .stFormSubmitButton > button span,
        [data-testid="stDownloadButton"] button p,
        [data-testid="stDownloadButton"] button span {{
            color: inherit !important;
            font-family: inherit !important;
            font-size: inherit !important;
            font-weight: inherit !important;
        }}
        .stButton > button:hover, .stFormSubmitButton > button:hover,
        [data-testid="stDownloadButton"] button:hover {{
            color: #FFFFFF !important;
            background: #3D52A0 !important;
            border-color: #3D52A0 !important;
            transform: translateY(-1px);
        }}
        .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {{
            color: #FFFFFF !important;
            background: #3D52A0 !important;
            border: 1px solid #7091E6 !important;
            font-weight: 600 !important;
        }}
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover {{
            color: #FFFFFF !important;
            background: #2B3C7E !important;
            border-color: #7091E6 !important;
            transform: translateY(-1px);
        }}
        [data-testid="stSidebar"] .stButton > button {{
            justify-content: flex-start !important;
            padding: .62rem .85rem .62rem 3.25rem !important;
            font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif !important;
            font-size: .95rem !important;
            font-weight: 600 !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            color: #FFFFFF !important;
            background: #7091E6 !important;
            border-left: 3px solid #EDE8F5 !important;
            font-weight: 800 !important;
        }}
        [data-testid="stSidebar"] .stButton > button:hover {{
            color: #FFFFFF !important;
            background: #7091E6 !important;
        }}
        .lec-nav-section {{
            margin: .9rem .25rem .4rem;
            color: #DCE2F2;
            font: 600 .68rem 'JetBrains Mono', monospace;
            letter-spacing: .12em;
        }}
        [class*="st-key-sidebar_brand"] img {{
            padding: 2px;
            border: 1px solid rgba(237,232,245,.5);
            border-radius: 14px;
            background: rgba(255,255,255,.12);
            box-shadow: 0 4px 14px rgba(20,27,56,.22);
        }}
        .lec-sidebar-brand {{
            color: #FFFFFF;
            font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
            font-size: 1.1rem;
            font-weight: 800;
            letter-spacing: -.02em;
        }}
        .lec-sidebar-brand small {{
            display: block;
            margin-top: .12rem;
            color: #EDE8F5;
            font: 500 .72rem 'Inter', 'Segoe UI', system-ui, sans-serif;
            letter-spacing: 0;
        }}
        [class*="st-key-home_hero"] > [data-testid="stVerticalBlock"] {{
            padding: clamp(1.2rem, 3vw, 2rem);
            background: linear-gradient(155deg, rgba(255,255,255,.96), rgba(237,232,245,.88)) !important;
            border: 1px solid rgba(112,145,230,.30) !important;
            border-radius: 20px !important;
            box-shadow: inset 0 1px 0 #FFFFFF, 0 16px 38px rgba(61,82,160,.12) !important;
        }}
        .lec-home-eyebrow {{
            margin-bottom: .45rem;
            color: #3D52A0;
            font: 600 .72rem 'JetBrains Mono', monospace;
            letter-spacing: .11em;
            text-transform: uppercase;
        }}
        .lec-home-title {{
            margin: 0;
            color: #141B38;
            font: 800 2.6rem/1.12 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
            letter-spacing: -.03em;
        }}
        .lec-home-subtitle {{
            max-width: 46rem;
            margin: .65rem 0 1rem;
            color: #334155;
            font: 500 .98rem/1.65 'Inter', 'Segoe UI', system-ui, sans-serif;
        }}
        .lec-home-summary {{
            padding: 1.15rem;
            color: #141B38;
            background: linear-gradient(155deg, #FFFFFF, #DCE2F2);
            border: 1px solid rgba(112,145,230,.30);
            border-radius: 16px;
            box-shadow: inset 0 1px 0 #FFFFFF, 0 8px 20px rgba(61,82,160,.08);
        }}
        .lec-home-summary-title {{ margin: 0 0 .7rem; color: #3D52A0; font: 700 .9rem 'Plus Jakarta Sans', sans-serif; }}
        .lec-home-summary-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .55rem; }}
        .lec-home-summary-item {{
            padding: .62rem .68rem;
            color: #141B38;
            background: rgba(255,255,255,.76);
            border: 1px solid rgba(112,145,230,.22);
            border-radius: 11px;
            font: 600 .76rem/1.35 'Inter', sans-serif;
        }}
        .lec-home-summary-item strong {{
            display: block;
            margin-bottom: .15rem;
            color: #3D52A0;
            font: 800 1rem 'Plus Jakarta Sans', sans-serif;
        }}
        .lec-subject-tag {{
            display: inline-flex;
            margin: .15rem .25rem .35rem 0;
            padding: .22rem .58rem;
            color: #3D52A0;
            background: #DCE2F2;
            border: 1px solid rgba(112,145,230,.28);
            border-radius: 999px;
            font: 600 .78rem 'JetBrains Mono', monospace;
        }}
        @media (max-width: 720px) {{
            .lec-home-title {{ font-size: 2.05rem; }}
            [class*="st-key-home_hero"] > [data-testid="stVerticalBlock"] {{ padding: 1rem; }}
        }}
        html, body, .stApp, [data-testid="stAppViewContainer"],
        [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
        label, input, textarea {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
            font-weight: 500 !important;
            font-size: 1rem !important;
            line-height: 1.65 !important;
        }}
        h1, h2, h3, [data-testid="stMarkdownContainer"] h1,
        [data-testid="stMarkdownContainer"] h2, [data-testid="stMarkdownContainer"] h3 {{
            font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
            font-weight: 800 !important;
            letter-spacing: -.03em !important;
        }}
        .lecvyn-hero-title {{
            margin: 0 !important;
            font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
            font-size: clamp(2.6rem, 4.2vw, 3.8rem) !important;
            font-weight: 800 !important;
            line-height: 1.08 !important;
            letter-spacing: -.04em !important;
            background: linear-gradient(135deg, #141B38 0%, #3D52A0 65%, #7091E6 100%);
            -webkit-background-clip: text;
            background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .lec-hero-title {{
            font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
            font-size: 2.3rem !important;
            font-weight: 800 !important;
            letter-spacing: -.03em !important;
            line-height: 1.12 !important;
        }}
        .lec-kpi-value, [data-testid="stMetricValue"] {{
            font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
            font-size: 2.75rem !important;
            font-weight: 800 !important;
            line-height: 1 !important;
        }}
        main h2, main h3, [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3 {{
            font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
            font-size: 1.45rem !important;
            font-weight: 700 !important;
            letter-spacing: -.02em !important;
            margin-bottom: .75rem !important;
        }}
        .lec-badge, .lec-kpi-label, .lec-kpi-detail, .lec-transcript-meta,
        .lec-status-pill, .lec-provider-pill, .lec-subject-tag {{
            font-family: 'JetBrains Mono', monospace !important;
            font-size: .76rem !important;
            font-weight: 600 !important;
            letter-spacing: .06em !important;
            text-transform: uppercase !important;
        }}
        .stButton > button, .stDownloadButton > button,
        [data-testid="stDownloadButton"] button, .stFormSubmitButton > button {{
            min-height: 44px !important;
            padding: .6rem 1.35rem !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-weight: 700 !important;
            font-size: .92rem !important;
            letter-spacing: -.01em !important;
            border-radius: 12px !important;
            transition: all .2s cubic-bezier(.16, 1, .3, 1) !important;
            box-shadow: 0 4px 12px rgba(61,82,160,.14) !important;
        }}
        .stButton > button p, .stButton > button span,
        .stDownloadButton > button p, .stDownloadButton > button span,
        [data-testid="stDownloadButton"] button p,
        [data-testid="stDownloadButton"] button span,
        .stFormSubmitButton > button p, .stFormSubmitButton > button span,
        [data-testid="stBaseButton-secondary"] p,
        [data-testid="stBaseButton-primary"] p {{
            color: inherit !important;
            font-weight: 700 !important;
            margin: 0 !important;
        }}
        .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"],
        [data-testid="stBaseButton-primary"] {{
            background: linear-gradient(135deg, #3D52A0 0%, #5673D6 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
        }}
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover,
        [data-testid="stBaseButton-primary"]:hover {{
            color: #FFFFFF !important;
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 20px rgba(61,82,160,.28) !important;
        }}
        .stButton > button[kind="secondary"], .stDownloadButton > button,
        [data-testid="stDownloadButton"] button, .stFormSubmitButton > button[kind="secondary"],
        [data-testid="stBaseButton-secondary"] {{
            background: {secondary_button_background} !important;
            color: {secondary_button_text} !important;
            border: 1.5px solid {secondary_button_border} !important;
        }}
        .stButton > button[kind="secondary"]:hover, .stDownloadButton > button:hover,
        [data-testid="stDownloadButton"] button:hover,
        [data-testid="stBaseButton-secondary"]:hover {{
            background: #3D52A0 !important;
            color: #FFFFFF !important;
        }}
        [data-testid="stToolbar"] {{
            visibility: visible !important;
            height: auto !important;
            opacity: 1 !important;
        }}
        [data-testid="stSidebarCollapseButton"],
        button[data-testid="stExpandSidebarButton"] {{
            display: none !important;
            visibility: hidden !important;
        }}
        [data-testid="stSidebar"] .stButton > button,
        [data-testid="stSidebar"] [data-testid="stBaseButton-secondary"],
        [data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {{
            display: flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
            width: 100% !important;
            min-height: 44px !important;
            padding: .62rem .85rem .62rem 3.25rem !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            text-align: left !important;
            background: rgba(28,39,86,.56) !important;
            border: 1px solid rgba(237,232,245,.24) !important;
            border-left: 3px solid transparent !important;
            border-radius: 12px !important;
            box-shadow: none !important;
        }}
        [data-testid="stSidebar"] .stButton > button p,
        [data-testid="stSidebar"] .stButton > button span,
        [data-testid="stSidebar"] [data-testid^="stBaseButton-"] p,
        [data-testid="stSidebar"] [data-testid^="stBaseButton-"] span {{
            display: block !important;
            visibility: visible !important;
            opacity: 1 !important;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif !important;
            font-size: .95rem !important;
            font-weight: 700 !important;
            line-height: 1.3 !important;
            text-align: left !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"],
        [data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {{
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            background: #7091E6 !important;
            border-color: rgba(255,255,255,.52) !important;
            border-left: 4px solid #EDE8F5 !important;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.24), 0 5px 16px rgba(20,27,56,.20) !important;
        }}
        [data-testid="stSidebar"] .stButton > button:hover,
        [data-testid="stSidebar"] [data-testid^="stBaseButton-"]:hover {{
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            background: #5673D6 !important;
            border-color: #EDE8F5 !important;
        }}
        .lec-sidebar-brand {{
            display: flex;
            flex-direction: column;
            gap: .16rem;
            padding: .2rem 0;
        }}
        .lec-sidebar-brand-name {{
            display: inline-block;
            color: #FFFFFF !important;
            font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
            font-size: 1.38rem !important;
            font-weight: 800 !important;
            letter-spacing: .075em !important;
            line-height: 1 !important;
            text-shadow: 0 2px 14px rgba(237,232,245,.32);
        }}
        .lec-sidebar-brand small {{
            color: #EDE8F5 !important;
            font-family: 'Inter', 'Segoe UI', system-ui, sans-serif !important;
            font-size: .76rem !important;
            font-weight: 600 !important;
            letter-spacing: .015em;
        }}
        [data-testid="stRadio"] [role="radiogroup"] {{
            display: flex !important;
            flex-wrap: wrap !important;
            gap: .45rem !important;
            padding: .25rem 0 .85rem !important;
            border-bottom: 1px solid rgba(61,82,160,.2) !important;
        }}
        [data-testid="stRadio"] [role="radiogroup"] label {{
            margin: 0 !important;
            padding: .48rem .82rem !important;
            color: #141B38 !important;
            background: rgba(255,255,255,.78) !important;
            border: 1px solid rgba(61,82,160,.22) !important;
            border-radius: 999px !important;
            cursor: pointer !important;
            transition: background .16s ease, color .16s ease, border-color .16s ease !important;
        }}
        [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked),
        [data-testid="stRadio"] [role="radiogroup"] [aria-checked="true"] {{
            color: #FFFFFF !important;
            background: #3D52A0 !important;
            border-color: #7091E6 !important;
        }}
        [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) *,
        [data-testid="stRadio"] [role="radiogroup"] [aria-checked="true"] * {{
            color: #FFFFFF !important;
        }}
        ::-webkit-scrollbar-track {{ background: #DCE2F2; }}
        ::-webkit-scrollbar-thumb {{ background: #8697C4; border-radius: 8px; }}
        ::-webkit-scrollbar-thumb:hover {{ background: #7091E6; }}
        {dark_mode_css}
        </style>
        """
    )


def render_hero_header(title, subtitle, badges=None):
    """Render a shared page hero and optional pill badges."""
    badge_html = "".join(
        f'<span class="lec-badge">{html.escape(str(badge))}</span>'
        for badge in (badges or [])
    )
    st.markdown(
        f"""
        <section class="lec-hero">
            <h1 class="lec-hero-title">{html.escape(str(title))}</h1>
            <p>{html.escape(str(subtitle))}</p>
            {"<div class='lec-badges'>" + badge_html + "</div>" if badge_html else ""}
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(metrics_list):
    """Render compact metric cards with accessible progress indicators."""
    cards = []
    for metric in metrics_list:
        progress = metric.get("progress", 1.0)
        try:
            progress = float(progress)
        except (TypeError, ValueError):
            progress = 0.0
        if not math.isfinite(progress):
            progress = 0.0
        progress = max(0.0, min(1.0, progress))
        label = html.escape(str(metric.get("label", "")))
        value = html.escape(str(metric.get("value", "")))
        icon = html.escape(str(metric.get("icon", "✦")))
        detail = html.escape(str(metric.get("detail", "")))
        cards.append(
            f"""
            <article class="lec-kpi">
                <div class="lec-kpi-top">
                    <span class="lec-kpi-label">{label}</span>
                    <span class="lec-kpi-icon" aria-hidden="true">{icon}</span>
                </div>
                <div class="lec-kpi-value">{value}</div>
                <div class="lec-progress" role="progressbar" aria-label="{label}"
                     aria-valuemin="0" aria-valuemax="100" aria-valuenow="{round(progress * 100)}">
                    <div class="lec-progress-fill" style="width:{progress * 100:.1f}%"></div>
                </div>
                {"<div class='lec-kpi-detail'>" + detail + "</div>" if detail else ""}
            </article>
            """
        )
    st.html(
        '<div class="lec-kpi-row">' + "".join(cards) + "</div>",
    )


def render_transcript_card(timestamp, text, is_on_topic, score):
    """Render a transcript segment with its topic decision and relevance score."""
    try:
        score_text = f"{float(score):.2f}"
    except (TypeError, ValueError):
        score_text = "—"
    state = "On-topic" if is_on_topic else "Filtered"
    style = "" if is_on_topic else " is-filtered"
    st.html(
        f"""
        <article class="lec-transcript{style}">
            <div class="lec-transcript-meta">
                <span class="lec-transcript-state">{state}</span>
                <span>{html.escape(str(timestamp))}</span>
                <span>Score {html.escape(score_text)}</span>
            </div>
            <div class="lec-transcript-text">{html.escape(str(text))}</div>
        </article>
        """
    )


def render_coverage_card(covered, missed, pyqs):
    """Render syllabus coverage and related past-paper matches."""
    groups = (
        ("Covered topics", covered),
        ("Missed or pending", missed),
        ("Related past exam questions", pyqs),
    )
    cards = []
    for title, items in groups:
        safe_items = "".join(f"<li>{html.escape(str(item))}</li>" for item in (items or []))
        if not safe_items:
            safe_items = "<li>None identified.</li>"
        cards.append(
            f'<section class="lec-coverage-group"><div class="lec-coverage-title">'
            f'{html.escape(title)}</div><ul>{safe_items}</ul></section>'
        )
    st.html(
        '<div class="lec-coverage-grid">' + "".join(cards) + "</div>",
    )
