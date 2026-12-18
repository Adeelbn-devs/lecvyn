from lecvyn import ui


def test_shared_html_components_use_safe_renderers(monkeypatch):
    rendered = []
    markdown_rendered = []
    monkeypatch.setattr(ui.st, "html", rendered.append)
    monkeypatch.setattr(
        ui.st,
        "markdown",
        lambda value, *args, **kwargs: markdown_rendered.append((value, kwargs)),
    )

    ui.inject_global_css()
    ui.render_hero_header("Title", "Subtitle", ["Badge"])
    ui.render_kpi_row([{"label": "Saved lectures", "value": 2}])
    ui.render_transcript_card("00:30", "<script>unsafe</script>", True, 0.9)
    ui.render_coverage_card(["Covered"], [], [])

    ui.inject_global_css("Study", dark_mode=True)
    assert len(rendered) == 5
    assert '[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]' in rendered[0]
    assert '[data-testid="stToolbar"], #MainMenu, footer' not in rendered[0]
    assert '[data-testid="stToolbar"]' in rendered[0]
    assert '[role="radiogroup"] label:has(input:checked)' in rendered[0]
    assert '[data-testid="stSidebarCollapseButton"]' in rendered[0]
    assert 'button[data-testid="stExpandSidebarButton"]' in rendered[0]
    assert 'display: none !important;' in rendered[0]
    for nav_key in (
        "home",
        "lectures",
        "study",
        "add_lecture",
        "ask_ai",
        "live_class",
        "syllabus",
        "data_manager",
    ):
        assert f"st-key-nav_{nav_key}" in rendered[0]
    assert rendered[0].count("data:image/png;base64,") == 8
    assert "lec-kpi-row" in rendered[1]
    assert "&lt;script&gt;unsafe&lt;/script&gt;" in rendered[2]
    assert "lec-coverage-grid" in rendered[3]
    assert "color-scheme: dark" in rendered[4]
    assert "--lec-page-start: #172033" in rendered[4]
    assert "main .stButton > button[kind=\"primary\"]" in rendered[4]
    assert '[data-baseweb="notification"]' in rendered[4]
    assert 'div[data-testid="stAlert"] > div' in rendered[4]
    assert any("fonts.googleapis.com" in value and options["unsafe_allow_html"] for value, options in markdown_rendered)
    hero, hero_options = next(
        (value, options)
        for value, options in markdown_rendered
        if 'class="lec-hero-title"' in value
    )
    assert 'class="lec-hero-title"' in hero
    assert hero_options["unsafe_allow_html"]
