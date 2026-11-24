"""UAC Care System Analytics: dashboard (version 5, three themes)."""
import sys
from datetime import date
from pathlib import Path

# Let the app find the `src` and `app` folders when started with `streamlit run app/app.py`
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

import numpy as np
import streamlit as st

from src.charts import (backlog_chart, calendar_heatmap, cbp_hhs_chart, cbp_share_chart,
                        cumulative_chart, net_intake_chart, story_chart, tank_diagram)
from src.kpis import compute_kpis
from src.metrics import list_flag_windows
from src.pipeline import build_dataset
from src.themes import THEMES
from style import caption, footnote, inject_css, masthead, section, stats_strip

st.set_page_config(page_title="UAC Care System Analytics", page_icon="📊", layout="wide")

if st.get_option("theme.base") != "light":
    st.warning("The theme file was not found. Run the app from the project root and check that "
               "`.streamlit/config.toml` exists there, then restart.")


@st.cache_data
def load_data():
    return build_dataset()


df = load_data()
reported = df[df["is_reported"]]
first_day = reported.index.min().date()
last_day = reported.index.max().date()


def clamp(start, end):
    return max(first_day, start), min(last_day, end)


def longest_window(flag_col):
    windows = list_flag_windows(df, flag_col)
    best = windows.sort_values("reports").iloc[-1]
    return best["start"], best["end"]


PRESETS = {
    "All": (first_day, last_day),
    "2023": clamp(date(2023, 1, 1), date(2023, 12, 31)),
    "2024": clamp(date(2024, 1, 1), date(2024, 12, 31)),
    "2025": clamp(date(2025, 1, 1), date(2025, 12, 31)),
    "Longest strain": longest_window("strain_flag"),
    "Longest relief": longest_window("relief_flag"),
}


def set_range(start, end):
    st.session_state["date_range"] = (start, end)


# ---------- Sidebar ----------
st.sidebar.header("Filters")
theme = st.sidebar.radio("Theme", list(THEMES), key="theme")
inject_css(theme)

st.sidebar.caption("Quick select")
st.session_state.setdefault("date_range", (first_day, last_day))
left, right = st.sidebar.columns(2)
for i, (label, (p_start, p_end)) in enumerate(PRESETS.items()):
    (left if i % 2 == 0 else right).button(
        label, on_click=set_range, args=(p_start, p_end), width="stretch", key=f"preset_{label}")

picked = st.sidebar.date_input(
    "Date range", min_value=first_day, max_value=last_day, key="date_range")

GRANULARITY = {"Daily": "D", "Weekly": "W", "Monthly": "M"}
granularity_label = st.sidebar.radio("Time view", list(GRANULARITY), horizontal=True)
granularity = GRANULARITY[granularity_label]

with st.sidebar.expander("Chart options"):
    show_daily = st.checkbox("Daily line", value=True)
    show_14d = st.checkbox("14-day average", value=True)
    show_7d = st.checkbox("7-day average", value=False)
    show_bands = st.checkbox("Strain and relief bands", value=True)
    st.caption("Daily line and rolling averages appear in the Daily view only.")

if len(picked) != 2:
    st.info("Pick an end date to complete the range.")
    st.stop()
start, end = picked

kpis = compute_kpis(df, start, end)
if kpis["reports"] == 0 or np.isnan(kpis["reports"]):
    st.warning("There are no reported days in this range. Try a wider range.")
    st.stop()

in_range = reported.loc[str(start):str(end)]
load = in_range["total_system_load"].astype(float)
first_val, last_val = load.iloc[0], load.iloc[-1]
change = kpis["total_children_change"]
peak_val, peak_date = load.max(), load.idxmax()
strain_pct = in_range["strain_flag"].astype("float64").mean() * 100
relief_pct = in_range["relief_flag"].astype("float64").mean() * 100

# ---------- Masthead: the headline states the finding ----------
if len(load) == 1:
    headline = f"{last_val:,.0f} children in federal care on {load.index[0]:%d %b %Y}"
    standfirst = "Only one reported day falls in this range. Pick a wider range to see a trend."
else:
    verb = "fell" if change < 0 else ("rose" if change > 0 else "held steady")
    headline = (f"Children in federal care {verb} from {first_val:,.0f} to {last_val:,.0f}"
                if change != 0 else f"Children in federal care held steady at {last_val:,.0f}")
    pct = f" ({abs(change) / first_val * 100:.0f}%)" if first_val > 0 and change != 0 else ""
    if strain_pct and relief_pct:
        share_sentence = (f" {strain_pct:.0f}% of reported days fall in a sustained strain window "
                          f"and {relief_pct:.0f}% in a sustained relief window.")
    elif strain_pct:
        share_sentence = f" {strain_pct:.0f}% of reported days fall in a sustained strain window."
    elif relief_pct:
        share_sentence = f" {relief_pct:.0f}% of reported days fall in a sustained relief window."
    else:
        share_sentence = ""
    standfirst = (
        f"Between {start:%d %b %Y} and {end:%d %b %Y}, the number of children in CBP custody and "
        f"HHS care {verb if change != 0 else 'did not change'}"
        + (f" by {abs(change):,.0f}{pct}." if change != 0 else ".")
        + f" The highest point was {peak_val:,.0f}, on {peak_date:%d %b %Y}."
        + share_sentence
    )
masthead("UAC care system analytics · CBP and HHS", headline, standfirst)

# ---------- The numbers, as a strip ----------
stats_strip([
    ("Children under care", f"{kpis['total_children_under_care']:,.0f}",
     f"on {end:%d %b %Y}, {change:+,.0f} since {start:%d %b %Y}"),
    ("Net intake pressure †", f"{kpis['net_intake_pressure']:+,.1f}",
     "children per reported day: transfers in minus discharges"),
    ("Volatility index", f"{kpis['volatility_index']:.2f}%",
     "average 14-day swing around the average"),
    ("Backlog rate †", f"{kpis['backlog_accumulation_rate']:+,.1f}",
     "children per calendar day"),
    ("Discharge offset †", f"{kpis['discharge_offset_ratio']:.2f}",
     "children discharged per child transferred in"),
], theme)
footnote("† Flow-based: built from transfers and discharges. In 2023 these did not match the real "
         "change in headcount, and the data does not explain why. Read them next to the first number.")

# ---------- Section 1: the hero chart ----------
section("The load on the system",
        "Children in CBP custody plus children in HHS care. Shaded bands mark sustained strain "
        "(the 14-day average stays in the top quarter of its own history) and sustained relief "
        "(the bottom quarter).")
st.plotly_chart(
    story_chart(df, start, end, granularity=granularity, show_daily=show_daily,
                show_7d=show_7d, show_14d=show_14d, show_windows=show_bands, theme=theme),
    width="stretch")

# ---------- Section 2: the two tanks ----------
section("Two tanks, three flows",
        "Children arrive in CBP custody, move to HHS care, and leave to sponsors. "
        "Each tank is drawn as full as it was on the last day of your range, compared with its own highest level.")
st.plotly_chart(tank_diagram(df, start, end, theme=theme), width="stretch")
caption("Arrow thickness shows the average number of children per reported day; the thickest "
        "possible arrow equals the highest monthly average in the data. The three flows do not have to "
        "balance, and in this dataset they do not fully explain changes in HHS care (see the notes below).")

# ---------- Section 3: the calendar ----------
section("Strain, week by week",
        "Each tile is one reported day. Darker or brighter means more children in care. Blank tiles are "
        "days with no report, mostly Fridays and Saturdays.")
st.plotly_chart(calendar_heatmap(df, start, end, theme=theme), width="stretch")

# ---------- Section 4: detail ----------
section("More detail")
tab_compare, tab_flow = st.tabs(["CBP and HHS", "Net intake and backlog"])

with tab_compare:
    cbp = in_range["cbp_custody"].astype(float)
    hhs = in_range["hhs_care"].astype(float)
    stats_strip([
        ("Average HHS care", f"{hhs.mean():,.0f}", "children per reported day"),
        ("Average CBP custody", f"{cbp.mean():,.0f}", "children per reported day"),
        ("CBP share of all children", f"{cbp.sum() / (cbp.sum() + hhs.sum()) * 100:.1f}%",
         "HHS holds the rest"),
    ], theme)
    st.plotly_chart(cbp_hhs_chart(df, start, end, granularity=granularity, theme=theme), width="stretch")
    st.plotly_chart(cbp_share_chart(df, start, end, theme=theme), width="stretch")

with tab_flow:
    net = in_range["net_daily_intake"].astype(float)
    care_backlog_pct = in_range["backlog_flag_care"].astype("float64").mean() * 100
    stats_strip([
        ("Reports with more in than out", f"{(net > 0).mean() * 100:.1f}%", "net intake above zero †"),
        ("Sustained backlog, by net intake", f"{kpis['backlog_report_share_pct']:.1f}%",
         "5+ reports in a row with positive net intake"),
        ("Sustained backlog, by HHS care", f"{care_backlog_pct:.1f}%",
         "5+ reports in a row where HHS care grew"),
    ], theme)
    st.plotly_chart(net_intake_chart(df, start, end, granularity=granularity, theme=theme), width="stretch")
    st.plotly_chart(cumulative_chart(df, start, end, theme=theme), width="stretch")
    caption("If the two lines drift apart, the transfers and discharges in the data do not explain the "
            "change in HHS care. This happens strongly in 2023.")
    st.plotly_chart(backlog_chart(df, start, end, theme=theme), width="stretch")

# ---------- Method and limits ----------
with st.expander("How to read this page, and its limits"):
    st.markdown(
        """
- **Children under care**: CBP custody + HHS care on the last reported day of the range.
- **Net intake pressure**: average (transfers into HHS - discharges) per reported day. Positive means more entering than leaving.
- **Volatility index**: standard deviation divided by the mean of the 14-day window, in percent. A fast fall also raises it.
- **Backlog accumulation**: total net intake divided by calendar days in the range.
- **Discharge offset**: total discharged divided by total transferred in.
- **Strain and relief** are relative to these three years (top and bottom quarter of the 14-day average). There is no official capacity figure in the data.
- **Reporting** happens mostly Sunday to Thursday, so averages are per reported day, and flows on unreported days are unknown.
- **Limitation**: in 2023, transfers minus discharges did not explain the rise in HHS care, and the dataset does not say why.
        """
    )