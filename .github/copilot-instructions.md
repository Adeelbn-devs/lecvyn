# LECVYN Product UI Design System

Keep the Architectural Periwinkle & Cobalt palette:

- Lavender canvas: `#EDE8F5`
- Soft mist/plinth surfaces: `#ADBBDA`, `#DCE2F2`
- Muted slate periwinkle: `#8697C4`
- Electric periwinkle: `#7091E6`
- Royal cobalt actions and accents: `#3D52A0`
- Midnight ink text: `#141B38`
- Secondary light-surface text: `#334155`
- Dark cobalt studio text: `#FFFFFF` primary and `#E2E8F0` secondary
- Support a persistent light/dark mode toggle; both modes must keep body text, cards, inputs, and buttons high-contrast.

## Typography

Load Google Fonts with an HTML `<link>` passed through `st.markdown(..., unsafe_allow_html=True)`; do not use `@import`. Use:

`Space Grotesk:wght@600;700;800`, `Plus Jakarta Sans:wght@600;700;800`, `Inter:wght@400;500;600;700`, and `JetBrains Mono:wght@500;600`.

Override Streamlit defaults with explicit selectors and `!important`:

```css
html, body, .stApp, [data-testid="stAppViewContainer"],
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
label, input, textarea {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
  font-weight: 500 !important;
  font-size: 1rem !important;
  line-height: 1.65 !important;
}
h1, h2, h3, [data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2, [data-testid="stMarkdownContainer"] h3 {
  font-family: 'Space Grotesk', 'Plus Jakarta Sans', sans-serif !important;
  font-weight: 800 !important;
  letter-spacing: -0.03em !important;
}
```

- Home display title: 2.6rem–3.8rem responsive, 800 weight, -0.04em tracking, 1.08 line height, with midnight-to-cobalt text gradient.
- Sub-page banner title: 2.3rem, 800 weight, -0.03em tracking.
- Section headers: 1.45rem, 700 weight, -0.02em tracking.
- KPI figures: Space Grotesk, 2.75rem, 800 weight, line-height 1.
- Eyebrows, badges, timestamps, and metadata: JetBrains Mono, .76rem, 600 weight, .06em tracking, uppercase.

## Buttons and action placement

- Style Streamlit button selectors explicitly, including `.stButton > button`, `.stDownloadButton > button`, `.stFormSubmitButton > button`, and `[data-testid="stBaseButton-*"]`.
- Base buttons use Plus Jakarta Sans, 700 weight, .92rem, 12px radius, 44px minimum height, and visible cobalt elevation.
- Primary buttons use a `#3D52A0` to `#5673D6` gradient, white text, and a 2px hover lift.
- Secondary buttons use white with `#141B38` text on light pages, or translucent white with white text and mint border in dark studio mode. Hover to cobalt with white text.
- Ensure nested button paragraphs/spans use `color: inherit !important`.
- Align card actions in a `[0.72, 0.28]` title/action row. Keep Home hero actions side-by-side: Start Live Class primary and Add Lecture secondary.

Use the following explicit `!important` rules as the styling baseline:

```css
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  font-family: 'Plus Jakarta Sans', sans-serif !important;
  font-weight: 700 !important;
  font-size: .92rem !important;
  letter-spacing: -.01em !important;
  border-radius: 12px !important;
  padding: .6rem 1.35rem !important;
  min-height: 44px !important;
  transition: all .2s cubic-bezier(.16, 1, .3, 1) !important;
  box-shadow: 0 4px 12px rgba(61,82,160,.14) !important;
}
.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, #3D52A0 0%, #5673D6 100%) !important;
  color: #FFFFFF !important;
  border: none !important;
}
.stButton > button[kind="primary"]:hover {
  transform: translateY(-2px) !important;
  box-shadow: 0 8px 20px rgba(61,82,160,.28) !important;
}
[data-testid="stBaseButton-secondary"] p,
[data-testid="stBaseButton-primary"] p {
  color: inherit !important;
  font-weight: 700 !important;
  margin: 0 !important;
}
```

## Layout and surfaces

- Home is a command center with an editorial split hero, working quick-launch actions, stats, three KPI plinths, recent lecture cards, and workflow/subject-jump panel.
- Keep the cobalt navigation rail grouped under Workspace and Live & Vault, use the supplied 48px PNG icons inside each unified full-width nav button, and include a branded logo badge plus a clear Light/Dark mode toggle. Do not show the provider Status card.
- Preserve the current architectural periwinkle page atmospheres, plinth cards, subtle grain, crisp borders, and high-contrast text.
- Use `#3D52A0` chart and Mermaid accents; Mermaid nodes use `#EDE8F5` and labels use `#141B38`.

## Streamlit and validation

- Keep the light Streamlit config: primary `#3D52A0`, background `#EDE8F5`, secondary background `#DCE2F2`, text `#141B38`.
- Keep the header transparent and default menu/footer chrome hidden. Keep the sidebar expanded and hide its collapse/reopen controls.
- Use custom HTML with escaping for dynamic values; pass `unsafe_allow_html=True` only for intentional, sanitized markup.
- Run `python -m py_compile app.py lecvyn/ui.py` after UI changes.
