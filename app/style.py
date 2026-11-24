"""Look and feel of the dashboard: one stylesheet, rebuilt for each theme."""
import streamlit as st

from src.themes import get_theme

FONTS = ("https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,600;8..60,700"
         "&family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@500;700"
         "&family=Poppins:wght@400;600;700;800&display=swap")


def build_css(theme_name):
    T = get_theme(theme_name)
    tiles = "".join(
        f".stats-tiles .stat:nth-child({i + 1}) {{background: {color};}}\n"
        for i, color in enumerate(T["tiles"])
    )
    return f"""
<style>
@import url('{FONTS}');
:root {{--paper:{T['paper']}; --panel:{T['panel']}; --side:{T['side']}; --ink:{T['ink']};
        --muted:{T['muted']}; --rule:{T['rule']}; --accent:{T['accent']};
        --display:{T['font_display']}; --numbers:{T['font_numbers']};}}

/* page and sidebar */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{background: var(--paper) !important;}}
[data-testid="stSidebar"], [data-testid="stSidebar"] > div:first-child {{background: var(--side) !important;}}
header[data-testid="stHeader"] {{background: transparent !important;}}
.block-container {{max-width: 1080px; padding-top: 2.4rem;}}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] label p, [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"], [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{color: var(--ink) !important;}}
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p, [data-testid="stMain"] [data-testid="stMarkdownContainer"] li {{color: var(--ink);}}

/* controls */
.stButton > button {{background: var(--panel) !important; border: 1px solid var(--rule) !important;}}
.stButton > button p {{color: var(--ink) !important;}}
.stButton > button:hover {{border-color: var(--accent) !important;}}
.stButton > button:hover p {{color: var(--accent) !important;}}
[data-baseweb="input"], [data-baseweb="base-input"], [data-testid="stDateInput"] input {{
    background: var(--panel) !important; color: var(--ink) !important;}}
[data-testid="stExpander"] {{background: var(--panel) !important; border: 1px solid var(--rule) !important; border-radius: 8px;}}
[data-testid="stExpander"] details, [data-testid="stExpander"] summary {{background: var(--panel) !important;}}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p,
[data-testid="stExpander"] p, [data-testid="stExpander"] li {{color: var(--ink) !important;}}
.stTabs [data-baseweb="tab"] p {{color: var(--muted) !important;}}
.stTabs [aria-selected="true"] p {{color: var(--accent) !important;}}
[data-baseweb="tab-highlight"] {{background-color: var(--accent) !important;}}

[data-testid="stDateInputField"] {{background: var(--panel) !important;}}
[data-testid="stDateInputField"] span {{color: var(--ink) !important;}}
[data-testid="stRadioOption"] > div > div:first-child {{background-color: var(--panel) !important; border-color: var(--muted) !important;}}
[data-testid="stRadioOption"][data-selected="true"] > div > div:first-child {{background-color: var(--accent) !important; border-color: var(--accent) !important;}}

/* editorial furniture */
.kicker {{font-size: 0.78rem; letter-spacing: 0.14em; text-transform: uppercase;
         color: var(--accent); font-weight: 700;}}
.headline {{font-family: var(--display); font-size: 2.7rem; line-height: 1.12; font-weight: 700;
           color: var(--ink); margin: 0.35rem 0 0.7rem 0;}}
.standfirst {{font-family: var(--display); font-size: 1.15rem; line-height: 1.55; color: var(--muted);
             max-width: 46rem;}}
.stats {{display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
        margin: 1.7rem 0 0.4rem 0;}}
.stat {{padding: 0.85rem 1rem 0.5rem 0;}}
.stat-label {{min-height: 2.2em; font-size: 0.72rem; letter-spacing: 0.08em; text-transform: uppercase;
             color: var(--muted); font-weight: 600;}}
.stat-num {{font-family: var(--numbers); font-size: 2.3rem; font-weight: 700; line-height: 1.15; color: var(--ink);}}
.stat-cap {{font-size: 0.82rem; color: var(--muted); line-height: 1.35;}}
.footnote {{font-size: 0.8rem; color: var(--muted); margin-bottom: 1.4rem;}}
.sec {{font-family: var(--display); font-size: 1.6rem; font-weight: 700; color: var(--ink);
      margin: 2.4rem 0 0.2rem 0; padding-top: 1rem; border-top: 1px solid var(--rule);}}
.sec-note {{color: var(--muted); font-size: 1rem; line-height: 1.5; margin: 0 0 0.6rem 0; max-width: 46rem;}}
.caption {{font-size: 0.82rem; color: var(--muted); line-height: 1.45; max-width: 46rem;}}

/* number strip: three looks */
.stats-rules {{border-top: 2px solid var(--ink);}}
.stats-rules .stat {{margin-right: 1rem; border-right: 1px solid var(--rule);}}
.stats-rules .stat:last-child {{border-right: none; margin-right: 0;}}
.stats-panels {{gap: 12px;}}
.stats-panels .stat {{background: var(--panel); border: 1px solid var(--rule); border-radius: 10px;
                     padding: 0.9rem 1rem; border-top: 3px solid var(--accent);}}
.stats-panels .stat-num {{color: var(--accent); text-shadow: 0 0 18px rgba(61,214,245,0.35);}}
.stats-tiles {{gap: 10px;}}
.stats-tiles .stat {{border-radius: 14px; padding: 1rem 1.1rem;}}
.stats-tiles .stat-label, .stats-tiles .stat-cap {{color: rgba(255,255,255,0.85);}}
.stats-tiles .stat-num {{color: #FFFFFF;}}
{tiles}
</style>
"""


def inject_css(theme_name):
    st.markdown(build_css(theme_name), unsafe_allow_html=True)


def masthead(kicker, headline, standfirst):
    st.markdown(
        f'<div class="kicker">{kicker}</div>'
        f'<div class="headline">{headline}</div>'
        f'<div class="standfirst">{standfirst}</div>',
        unsafe_allow_html=True,
    )


def stats_strip(items, theme_name):
    """items: list of (label, number, caption). The look depends on the theme."""
    style = get_theme(theme_name)["stat_style"]
    cells = "".join(
        f'<div class="stat"><div class="stat-label">{label}</div>'
        f'<div class="stat-num">{number}</div><div class="stat-cap">{caption}</div></div>'
        for label, number, caption in items
    )
    st.markdown(f'<div class="stats stats-{style}">{cells}</div>', unsafe_allow_html=True)


def footnote(text):
    st.markdown(f'<div class="footnote">{text}</div>', unsafe_allow_html=True)


def section(title, note=""):
    note_html = f'<p class="sec-note">{note}</p>' if note else ""
    st.markdown(f'<div class="sec">{title}</div>{note_html}', unsafe_allow_html=True)


def caption(text):
    st.markdown(f'<div class="caption">{text}</div>', unsafe_allow_html=True)