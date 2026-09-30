"""Shared dashboard components: dark theme, KPI cards, status badges, chart styling, result loading.

The dashboard never computes metrics. It only reads files written by the audit engine
(through core.result_store) and formats them.
"""
import html

import altair as alt
import pandas as pd
import streamlit as st

from core import result_store

# ---- palette: validated reference palette, dark-mode steps --------------------------------------
SERIES = ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181", "#008300", "#9085e9", "#e66767"]
GROUP_COLORS = {"icmp": SERIES[0], "tcp": SERIES[1], "udp": SERIES[2]}
# Ordinal priority ramp (blue). On a dark surface the most urgent tier is the most luminous.
TIER_COLORS = {"LOW": "#256abf", "MEDIUM": "#3987e5", "HIGH": "#6da7ec", "CRITICAL": "#b7d3f6"}
STATUS = {"good": "#0ca30c", "warning": "#fab219", "serious": "#ec835a", "critical": "#d03b3b",
          "neutral": "#7c8799"}
SEVERITY_COLORS = {"Low": STATUS["good"], "Moderate": STATUS["warning"], "High": STATUS["serious"],
                   "Critical": STATUS["critical"]}

PAGE, SURFACE, RAISED = "#0b0f17", "#121826", "#182033"
INK, INK2, MUTED = "#e8edf5", "#a9b4c4", "#7c8799"
GRID, AXIS, BORDER = "#222b3b", "#2f3a4f", "rgba(148,163,184,0.16)"
ACCENT = SERIES[0]

STATUS_STYLE = {
    "NORMAL": ("good", "●"), "MONITOR": ("warning", "▲"), "HUMAN REVIEW REQUIRED": ("critical", "■"),
    "BASELINE": ("neutral", "○"), "COMPLETE": ("good", "✓"), "NOT RUN": ("critical", "✕"),
    "Satisfied": ("good", "✓"), "Partially satisfied": ("warning", "▲"), "Not satisfied": ("critical", "✕"),
    "Low": ("good", "●"), "Medium": ("warning", "▲"), "Moderate": ("warning", "▲"), "High": ("serious", "◆"),
    "Critical": ("critical", "■"), "PASS": ("good", "✓"), "PARTIAL": ("warning", "▲"), "FAIL": ("critical", "✕"),
    "ACCEPTABLE": ("good", "✓"), "REVIEW": ("warning", "▲"), "CONCERN": ("critical", "✕"),
}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, label, textarea {{font-family: 'Inter', system-ui, sans-serif;}}
code, .mono {{font-family: 'JetBrains Mono', ui-monospace, monospace;}}

/* ---------- ambient background (matches the landing page) ---------- */
.stApp {{background:
    radial-gradient(1100px 520px at 78% -8%, rgba(57,135,229,0.16), transparent 60%),
    radial-gradient(900px 480px at -8% 18%, rgba(144,133,233,0.10), transparent 60%),
    radial-gradient(800px 600px at 50% 110%, rgba(25,158,112,0.06), transparent 60%), {PAGE};
  background-attachment: fixed;}}
.stApp:before {{content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0;
  background-image: linear-gradient(rgba(57,135,229,0.045) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(57,135,229,0.045) 1px, transparent 1px);
  background-size: 48px 48px; mask-image: radial-gradient(ellipse at 50% 0%, #000 10%, transparent 70%);}}
[data-testid="stHeader"] {{background: transparent;}}
[data-testid="stMainBlockContainer"], .block-container {{padding-top: 2.4rem; padding-bottom: 4rem; max-width: 1440px;}}
::-webkit-scrollbar {{width: 10px; height: 10px;}}
::-webkit-scrollbar-thumb {{background: #25304a; border-radius: 10px; border: 2px solid {PAGE};}}
::-webkit-scrollbar-thumb:hover {{background: #33416a;}}
::-webkit-scrollbar-track {{background: transparent;}}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {{background: linear-gradient(180deg, rgba(18,24,38,0.96), rgba(11,15,23,0.98));
  border-right: 1px solid {BORDER}; backdrop-filter: blur(12px);}}
[data-testid="stNavSectionHeader"] {{font: 700 0.66rem 'JetBrains Mono', monospace !important; letter-spacing: 0.16em;
  text-transform: uppercase; color: {MUTED} !important; margin-top: 0.6rem;}}
[data-testid="stSidebarNavLink"] {{border-radius: 10px; margin: 1px 0; transition: background .2s, transform .2s;}}
[data-testid="stSidebarNavLink"]:hover {{background: rgba(57,135,229,0.10); transform: translateX(2px);}}
[data-testid="stSidebarNavLink"][aria-current="page"] {{background: linear-gradient(90deg, rgba(57,135,229,0.28), rgba(144,133,233,0.10));
  box-shadow: inset 3px 0 0 {ACCENT};}}
[data-testid="stSidebarNavLink"][aria-current="page"] span {{color: #fff !important; font-weight: 700;}}
[data-testid="stSidebarNavSeparator"] {{border-color: {BORDER};}}

/* ---------- typography ---------- */
h1, h2, h3, h4 {{letter-spacing: -0.015em; color: {INK};}}
h4 {{font-weight: 800; font-size: 1.05rem; margin-top: 1rem; display: flex; align-items: center; gap: 10px;}}
h4:before {{content: ""; width: 4px; height: 1.05em; border-radius: 4px; flex: none;
  background: linear-gradient(180deg, {ACCENT}, #9085e9); box-shadow: 0 0 12px rgba(57,135,229,0.6);}}
.sa-kicker {{display: inline-flex; align-items: center; gap: 8px; font: 700 0.68rem 'JetBrains Mono', monospace;
  letter-spacing: 0.18em; color: #b7d3f6; text-transform: uppercase; padding: 5px 12px; border-radius: 999px;
  background: rgba(57,135,229,0.12); border: 1px solid rgba(109,167,236,0.35); margin-bottom: 0.7rem;}}
.sa-kicker:before {{content: ""; width: 6px; height: 6px; border-radius: 50%; background: #6da7ec; box-shadow: 0 0 8px #6da7ec;}}
.sa-title {{font-size: 2.5rem; font-weight: 900; margin: 0.1rem 0 0.35rem 0; letter-spacing: -0.03em; line-height: 1.08;
  background: linear-gradient(92deg, #ffffff 0%, #cfe0f7 45%, #9d93ee 100%); -webkit-background-clip: text;
  background-clip: text; color: transparent;}}
.sa-lede {{color: {INK2}; font-size: 1rem; margin-bottom: 1.4rem; max-width: 72rem; line-height: 1.65;}}

/* ---------- cards ---------- */
@keyframes saUp {{from {{opacity: 0; transform: translateY(10px);}} to {{opacity: 1; transform: none;}}}}
.sa-card {{position: relative; height: 100%; min-height: 124px; padding: 1rem 1.1rem; border-radius: 16px; overflow: hidden;
  background: linear-gradient(160deg, rgba(30,40,62,0.78) 0%, rgba(18,24,38,0.82) 55%, rgba(14,19,30,0.9) 100%);
  border: 1px solid {BORDER}; backdrop-filter: blur(8px); box-shadow: 0 10px 30px rgba(0,0,0,0.28);
  transition: transform .25s ease, box-shadow .25s ease, border-color .25s ease; animation: saUp .5s ease both;}}
.sa-card:before {{content: ""; position: absolute; inset: 0 0 auto 0; height: 2px;
  background: linear-gradient(90deg, var(--accent, {ACCENT}), transparent 85%);}}
.sa-card:after {{content: ""; position: absolute; width: 160px; height: 160px; right: -60px; top: -70px; border-radius: 50%;
  background: radial-gradient(circle, var(--accent, {ACCENT}), transparent 70%); opacity: 0.10; pointer-events: none;}}
.sa-card:hover {{transform: translateY(-3px); border-color: rgba(109,167,236,0.38);
  box-shadow: 0 16px 40px rgba(0,0,0,0.35), 0 0 0 1px rgba(109,167,236,0.10), 0 0 30px rgba(57,135,229,0.10);}}
.sa-card .lbl {{font: 700 0.64rem 'JetBrains Mono', monospace; letter-spacing: 0.14em; text-transform: uppercase; color: {MUTED};}}
.sa-card .val {{font-size: 1.85rem; font-weight: 900; margin: 0.35rem 0 0.25rem 0; line-height: 1.1; letter-spacing: -0.02em;
  word-break: break-word; font-variant-numeric: tabular-nums;
  background: linear-gradient(180deg, #ffffff, #c9d9f0); -webkit-background-clip: text; background-clip: text; color: transparent;}}
.sa-card .val.small {{font-size: 1.05rem; font-weight: 800; -webkit-text-fill-color: {INK}; color: {INK};}}
.sa-card .cap {{font-size: 0.78rem; color: {INK2}; line-height: 1.45;}}
.sa-grid {{display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 14px;}}
.sa-grid > .sa-card:nth-child(2) {{animation-delay: .05s;}} .sa-grid > .sa-card:nth-child(3) {{animation-delay: .1s;}}
.sa-grid > .sa-card:nth-child(4) {{animation-delay: .15s;}} .sa-grid > .sa-card:nth-child(5) {{animation-delay: .2s;}}
.sa-grid > .sa-card:nth-child(6) {{animation-delay: .25s;}} .sa-grid > .sa-card:nth-child(n+7) {{animation-delay: .3s;}}

/* ---------- badges ---------- */
.sa-badge {{display: inline-flex; align-items: center; gap: 7px; padding: 4px 12px; border-radius: 999px;
  font: 700 0.72rem 'JetBrains Mono', monospace; letter-spacing: 0.04em; border: 1px solid; white-space: nowrap;
  background: rgba(255,255,255,0.04); color: {INK}; -webkit-text-fill-color: {INK};}}
.sa-badge > span:first-child {{filter: drop-shadow(0 0 6px currentColor);}}

/* ---------- panels, hero, flows ---------- */
.sa-panel {{background: linear-gradient(160deg, rgba(24,32,51,0.75), rgba(15,20,32,0.85)); border: 1px solid {BORDER};
  border-radius: 18px; padding: 1.15rem 1.3rem; margin-bottom: 0.9rem; backdrop-filter: blur(8px);
  box-shadow: 0 10px 30px rgba(0,0,0,0.25);}}
.sa-hero-top {{position: relative; overflow: hidden; border-radius: 22px; padding: 1.8rem 2rem; margin-bottom: 1.3rem;
  border: 1px solid rgba(109,167,236,0.28);
  background: radial-gradient(600px 240px at 90% 0%, rgba(144,133,233,0.25), transparent 70%),
              linear-gradient(125deg, rgba(57,135,229,0.26), rgba(18,24,38,0.92) 55%);
  box-shadow: 0 20px 60px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.06);}}
.sa-hero-top:after {{content: ""; position: absolute; inset: 0; pointer-events: none; opacity: 0.5;
  background: repeating-linear-gradient(to bottom, rgba(255,255,255,0.02) 0 1px, transparent 1px 3px);}}
.sa-hero-top .brand {{font: 700 0.74rem 'JetBrains Mono', monospace; letter-spacing: 0.3em; color: #b7d3f6;}}
.sa-hero-top .headline {{font-size: 2.4rem; font-weight: 900; margin: 0.35rem 0 0.45rem 0; line-height: 1.1; letter-spacing: -0.03em;
  background: linear-gradient(92deg, #fff, #cfe0f7 50%, #9d93ee); -webkit-background-clip: text; background-clip: text; color: transparent;}}
.sa-hero-top .sub {{color: {INK2}; font-size: 1rem; max-width: 62rem; line-height: 1.6;}}
.sa-flow {{display: flex; flex-wrap: wrap; align-items: stretch; gap: 8px;}}
.sa-node {{background: rgba(24,32,51,0.8); border: 1px solid {BORDER}; border-radius: 12px; padding: 10px 14px;
  font-size: 0.83rem; font-weight: 700; color: {INK}; transition: transform .2s, border-color .2s;}}
.sa-node:hover {{transform: translateY(-2px); border-color: rgba(109,167,236,0.45);}}
.sa-node.hl {{border-color: {ACCENT}; box-shadow: 0 0 0 1px {ACCENT} inset, 0 0 22px rgba(57,135,229,0.35);
  background: linear-gradient(160deg, rgba(57,135,229,0.22), rgba(24,32,51,0.8));}}
.sa-node .sub {{display: block; font-weight: 500; font-size: 0.71rem; color: {INK2}; margin-top: 2px;}}
.sa-arrow {{color: #6da7ec; font-size: 1rem; align-self: center; text-shadow: 0 0 8px rgba(109,167,236,.6);}}
.sa-hero {{border-radius: 20px; padding: 1.3rem 1.5rem; border: 1px solid; position: relative; overflow: hidden;
  background: linear-gradient(160deg, rgba(30,40,62,0.8), rgba(14,19,30,0.92)); box-shadow: 0 16px 50px rgba(0,0,0,0.35);}}
.sa-hero .state {{font-size: 1.9rem; font-weight: 900; letter-spacing: 0.01em; color: {INK};}}
.sa-hero ul {{margin: 0.3rem 0 0.2rem 1.1rem; padding: 0; color: {INK2};}}
.sa-hero .lbl {{font: 700 0.7rem 'JetBrains Mono', monospace; letter-spacing: .14em; color: {MUTED};}}
.sa-chain {{display: grid; grid-template-columns: 150px 1fr; gap: 4px 14px;}}
.sa-chain .stage {{font: 700 0.66rem 'JetBrains Mono', monospace; letter-spacing: 0.16em; color: {MUTED};
  text-transform: uppercase; padding-top: 13px; text-align: right;}}
.sa-chain .exp {{background: linear-gradient(160deg, rgba(24,32,51,0.8), rgba(15,20,32,0.85)); border: 1px solid {BORDER};
  border-left: 3px solid {ACCENT}; border-radius: 12px; padding: 10px 14px; font-size: 0.86rem; color: {INK2};
  transition: transform .2s, box-shadow .2s;}}
.sa-chain .exp:hover {{transform: translateX(3px); box-shadow: 0 0 24px rgba(57,135,229,0.15);}}
.sa-chain .exp b {{color: {INK};}}
.sa-chain .down {{grid-column: 2; color: #6da7ec; padding-left: 14px; line-height: 0.9;}}
.sa-muted {{color: {MUTED}; font-size: 0.8rem;}}
.sa-banner {{border-radius: 14px; padding: 0.85rem 1.1rem; font-weight: 700; margin-bottom: 1rem; border: 1px solid;
  background: linear-gradient(160deg, rgba(30,40,62,0.8), rgba(14,19,30,0.9)); color: {INK};}}
.sa-brand {{font-weight: 800; font-size: 1.15rem; letter-spacing: 0.22em; color: {INK};}}
.sa-sub {{font-size: 0.74rem; color: {INK2}; margin-top: 2px;}}

/* ---------- plain-English insight boxes ---------- */
.sa-insight {{position: relative; background: linear-gradient(160deg, rgba(57,135,229,0.09), rgba(144,133,233,0.05));
  border: 1px solid rgba(109,167,236,0.22); border-radius: 14px; padding: 0.85rem 1.1rem 0.85rem 1.25rem;
  margin: 0.35rem 0 1.2rem 0; color: {INK2}; font-size: 0.88rem; line-height: 1.6; overflow: hidden;}}
.sa-insight:before {{content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
  background: linear-gradient(180deg, #6da7ec, #9085e9);}}
.sa-insight .ttl {{color: #b7d3f6; font: 700 0.7rem 'JetBrains Mono', monospace; letter-spacing: 0.12em;
  text-transform: uppercase; margin-bottom: 0.35rem;}}
.sa-insight b {{color: {INK};}}
.sa-insight ul {{margin: 0.2rem 0 0 1.1rem; padding: 0;}}
.sa-insight li {{margin-bottom: 0.25rem;}}
.sa-insight li::marker {{color: #6da7ec;}}

/* ---------- charts, tables, expanders, tabs ---------- */
[data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"], .stVegaLiteChart {{
  border: 1px solid {BORDER}; border-radius: 16px; overflow: hidden; background: {SURFACE};
  box-shadow: 0 10px 30px rgba(0,0,0,0.25); padding: 6px 4px 2px 4px;}}
[data-testid="stDataFrame"] {{border: 1px solid {BORDER}; border-radius: 14px; overflow: hidden;
  box-shadow: 0 10px 30px rgba(0,0,0,0.22);}}
[data-testid="stExpander"] details {{border: 1px solid {BORDER} !important; border-radius: 14px !important;
  background: rgba(18,24,38,0.6);}}
[data-testid="stExpander"] summary:hover {{color: #b7d3f6;}}
.stTabs [data-baseweb="tab-list"] {{gap: 6px; border-bottom: 1px solid {BORDER};}}
.stTabs [data-baseweb="tab"] {{border-radius: 10px 10px 0 0; padding: 8px 16px; background: rgba(18,24,38,0.6);}}
.stTabs [aria-selected="true"] {{background: linear-gradient(180deg, rgba(57,135,229,0.25), rgba(18,24,38,0.6));}}

/* ---------- controls ---------- */
.stButton > button, [data-testid="stDownloadButton"] button {{border-radius: 999px !important;
  border: 1px solid rgba(109,167,236,0.5) !important; background: rgba(57,135,229,0.12) !important;
  font-weight: 700 !important; letter-spacing: 0.03em; transition: all .2s ease !important;}}
.stButton > button:hover, [data-testid="stDownloadButton"] button:hover {{background: rgba(57,135,229,0.28) !important;
  box-shadow: 0 0 22px rgba(57,135,229,0.35);}}
[data-baseweb="select"] > div, [data-baseweb="input"] > div, .stTextInput input {{border-radius: 12px !important;
  background: rgba(18,24,38,0.8) !important; border-color: {BORDER} !important;}}
[data-baseweb="tag"] {{background: rgba(57,135,229,0.25) !important; border-radius: 8px !important;}}
[data-testid="stAlert"] {{border-radius: 14px;}}

@media (max-width: 1180px) {{ [data-testid="stHorizontalBlock"] {{flex-wrap: wrap; gap: 0.5rem;}}
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{min-width: 100% !important; flex: 1 1 100% !important;}} }}
@media (max-width: 640px) {{ .sa-chain {{grid-template-columns: 1fr;}} .sa-chain .stage {{text-align: left;}}
                             .sa-chain .down {{grid-column: 1;}} .sa-title {{font-size: 1.7rem;}}
                             .sa-hero-top .headline {{font-size: 1.6rem;}} .sa-hero-top {{padding: 1.3rem;}} }}
@media (prefers-reduced-motion: reduce) {{ .sa-card, .sa-node, .sa-chain .exp {{animation: none; transition: none;}} }}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def esc(x) -> str:
    return html.escape(str(x))


def status_color(status: str) -> str:
    return STATUS[STATUS_STYLE.get(status, ("neutral", ""))[0]]


def badge(status: str, text: str = None) -> str:
    key, icon = STATUS_STYLE.get(status, ("neutral", "●"))
    color = STATUS[key]
    return (f'<span class="sa-badge" style="border-color:{color}"><span style="color:{color}">{icon}</span>'
            f'{esc(text or status)}</span>')


def page_header(kicker: str, title: str, lede: str):
    st.markdown(f'<div class="sa-kicker">{esc(kicker)}</div><div class="sa-title">{esc(title)}</div>'
                f'<div class="sa-lede">{lede}</div>', unsafe_allow_html=True)


def card_html(label: str, value, caption: str = "", status: str = None, small: bool = False, accent: str = None) -> str:
    val = badge(status, value) if status else esc(value)
    cls = "val small" if (small or status) else "val"
    acc = accent or (status_color(status) if status else ACCENT)
    return (f'<div class="sa-card" style="--accent:{acc}"><div class="lbl">{esc(label)}</div>'
            f'<div class="{cls}">{val}</div><div class="cap">{caption}</div></div>')


def card(**kw):
    st.markdown(card_html(**kw), unsafe_allow_html=True)


def card_row(cards: list, per_row: int = None, min_width: int = 190):
    """Responsive grid: as many cards per row as fit (never narrower than min_width px)."""
    html_cards = "".join(card_html(**c) for c in cards)
    st.markdown(f'<div class="sa-grid" style="grid-template-columns: repeat(auto-fill, minmax({min_width}px, 1fr))">'
                f'{html_cards}</div>', unsafe_allow_html=True)
    st.write("")


def banner(text: str, status: str, detail: str = ""):
    key, icon = STATUS_STYLE.get(status, ("neutral", "●"))
    color = STATUS[key]
    st.markdown(f'<div class="sa-banner" style="border-color:{color};box-shadow: inset 4px 0 0 {color}">'
                f'<span style="color:{color}">{icon}</span> {esc(text)}'
                + (f'<br><span style="font-weight:400;color:{INK2}">{esc(detail)}</span>' if detail else "")
                + '</div>', unsafe_allow_html=True)


def insight(shows: str = None, read: str = None, result: str = None, bullets: list = None,
            title: str = "ⓘ  What this means"):
    """Plain-English explanation box shown under a chart or card group.
    shows = what it is, read = how to read it, result = what OUR numbers say, bullets = one line per item."""
    parts = [f'<div class="ttl">{esc(title)}</div>']
    if shows:
        parts.append(f"<div><b>What it shows:</b> {shows}</div>")
    if read:
        parts.append(f"<div><b>How to read it:</b> {read}</div>")
    if result:
        parts.append(f"<div><b>What our result means:</b> {result}</div>")
    if bullets:
        parts.append("<ul>" + "".join(f"<li>{b}</li>" for b in bullets) + "</ul>")
    st.markdown(f'<div class="sa-insight">{"".join(parts)}</div>', unsafe_allow_html=True)


def pct(x, d=1):
    return "—" if x is None or pd.isna(x) else f"{100 * x:.{d}f}%"


def num(x, d=3):
    return "—" if x is None or pd.isna(x) else f"{x:.{d}f}"


# ---- result loading -----------------------------------------------------------------------------
class Missing(Exception):
    pass


@st.cache_data(show_spinner=False)
def _json(key, name, stamp):
    return result_store.load_json(key, name)


@st.cache_data(show_spinner=False)
def _csv(key, name, stamp):
    return result_store.load_csv(key, name)


def _stamp(key):
    return result_store.status(key).get("completed_at")


def J(key: str, name: str):
    try:
        return _json(key, name, _stamp(key))
    except result_store.ResultsNotFound:
        raise Missing(key)


def C(key: str, name: str) -> pd.DataFrame:
    try:
        return _csv(key, name, _stamp(key)).copy()
    except result_store.ResultsNotFound:
        raise Missing(key)


def missing_results(key: str = ""):
    st.error(f"Audit results not found{(' for ' + key) if key else ''}.\n\n"
             "Please run:\n\n```\npython run_all_experiments.py\n```")


# ---- charts ---------------------------------------------------------------------------------------
def style(chart, height=300):
    return (chart.properties(height=height, background=SURFACE, padding={"left": 8, "right": 12, "top": 10, "bottom": 6})
            .configure_view(stroke=None)
            .configure_axis(labelColor=INK2, titleColor=MUTED, gridColor=GRID, domainColor=AXIS, tickColor=AXIS,
                            labelFontSize=11, titleFontSize=11, titleFontWeight=600, labelFont="Inter", titleFont="Inter")
            .configure_legend(labelColor=INK2, titleColor=MUTED, orient="top", labelFontSize=11, titleFontSize=11,
                              symbolSize=90, labelFont="Inter", titleFont="Inter")
            .configure_text(font="Inter")
            .configure_title(color=INK, fontSize=13, anchor="start", fontWeight="bold", font="Inter"))


def chart(c, height=300, caption: str = None):
    st.altair_chart(style(c, height), width="stretch")
    if caption:
        st.caption(caption)


def scale_for(mapping: dict) -> alt.Scale:
    return alt.Scale(domain=list(mapping), range=list(mapping.values()))


def threshold_rule(value: float, label: str, color: str = MUTED):
    """Dashed horizontal threshold line with a text label."""
    df = pd.DataFrame({"y": [value], "label": [label]})
    rule = alt.Chart(df).mark_rule(strokeDash=[5, 4], color=color, strokeWidth=1.5).encode(y="y:Q")
    text = alt.Chart(df).mark_text(align="left", dx=4, dy=-6, color=INK2, fontSize=10).encode(
        y="y:Q", x=alt.value(2), text="label:N")
    return rule + text
