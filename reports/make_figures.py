"""Build the figures used in the research paper and the executive summary.

Run from the project root:   python reports/make_figures.py
Figures are written to reports/figures/. They are drawn only from the processed data,
so anyone can regenerate them.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from src.forecast import backtest, summarize_backtest
from src.metrics import list_flag_windows
from src.pipeline import build_dataset
from src.themes import THEMES

T = THEMES["Editorial"]
OUT = ROOT / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": "#B8B2A6", "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 11,
    "axes.titlelocation": "left", "axes.labelcolor": T["ink"], "xtick.color": T["muted"],
    "ytick.color": T["muted"], "text.color": T["ink"], "figure.dpi": 100, "savefig.dpi": 200,
    "savefig.bbox": "tight", "savefig.facecolor": "white",
})

df = build_dataset()
rep = df[df["is_reported"]]
load = rep["total_system_load"].astype(float)
hhs = rep["hhs_care"].astype(float)
cbp = rep["cbp_custody"].astype(float)


def finish(ax, ylabel=None):
    ax.grid(axis="y", color=T["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    if ylabel:
        ax.set_ylabel(ylabel)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)
    print("saved", name)


# Figure 1: total load with strain and relief windows
fig, ax = plt.subplots(figsize=(10, 4.0))
ax.plot(load.index, load, color=T["gray"], linewidth=1.0, label="Daily")
ax.plot(rep.index, rep["load_avg_14d"], color=T["line"], linewidth=2.4, label="14-day average")
for flag, color, label in [("strain_flag", T["red"], "STRAIN"), ("relief_flag", T["green"], "RELIEF")]:
    for _, w in list_flag_windows(df, flag).iterrows():
        s, e = pd.Timestamp(w["start"]), pd.Timestamp(w["end"])
        ax.axvspan(s, e, color=color, alpha=0.12, linewidth=0)
        if (e - s).days >= 30:
            ax.text(s + (e - s) / 2, ax.get_ylim()[1] * 0.0 + 12600, label, color=color, ha="center",
                    fontsize=8, fontweight="bold")
peak = load.idxmax()
ax.annotate(f"Peak {load.max():,.0f}\n{peak:%d %b %Y}", xy=(peak, load.max()), xytext=(peak + pd.Timedelta(days=110), 10150),
            arrowprops=dict(arrowstyle="-", color=T["muted"]), fontsize=8.5)
ax.annotate(f"{load.iloc[-1]:,.0f}\n{load.index[-1]:%d %b %Y}", xy=(load.index[-1], load.iloc[-1]),
            xytext=(load.index[-1] - pd.Timedelta(days=95), 5200), arrowprops=dict(arrowstyle="-", color=T["muted"]), fontsize=8.5)
ax.set_ylim(0, 13500)
ax.set_title("Total children under care (CBP custody + HHS care)")
ax.legend(frameon=False, loc="lower left", ncol=2)
finish(ax, "Children")
save(fig, "fig1_load_overview.png")

# Figure 2: calendar heatmap
weeks = rep.index.to_period("W-SAT").start_time
table = pd.DataFrame({"week": weeks, "dow": (rep.index.dayofweek + 1) % 7, "load": load.values})
z = table.pivot(index="dow", columns="week", values="load").reindex(range(7))
all_weeks = pd.date_range(z.columns.min(), z.columns.max(), freq="7D")
z = z.reindex(columns=all_weeks)
cmap = LinearSegmentedColormap.from_list("heat", [(p, c) for p, c in T["heat"]])
cmap.set_bad("white")
fig, ax = plt.subplots(figsize=(10, 2.6))
im = ax.imshow(np.ma.masked_invalid(z.values), aspect="auto", cmap=cmap, vmin=load.min(), vmax=load.max(),
               interpolation="nearest")
ax.set_yticks(range(7), ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"])
ticks = [i for i, w in enumerate(all_weeks) if w.month in (1, 7) and w.day <= 7]
ax.set_xticks(ticks, [all_weeks[i].strftime("%b %Y") for i in ticks])
for s in ax.spines.values():
    s.set_visible(False)
cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
cb.set_label("Children")
ax.set_title("Every reported day as a tile (blank = no report)")
save(fig, "fig2_calendar_heatmap.png")

# Figure 3: CBP vs HHS
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.2), sharex=True)
a1.fill_between(hhs.index, hhs, color=T["line"], alpha=0.15)
a1.plot(hhs.index, hhs, color=T["line"], linewidth=1.6)
a1.set_title("HHS care: children in care shelters")
a2.fill_between(cbp.index, cbp, color=T["amber"], alpha=0.18)
a2.plot(cbp.index, cbp, color=T["amber"], linewidth=1.3)
a2.set_title("CBP custody: children held at the border")
finish(a1, "Children")
finish(a2, "Children")
save(fig, "fig3_cbp_vs_hhs.png")

# Figure 4: do the flows explain the change in HHS care?
net = rep["net_daily_intake"].astype(float)
cum = net.cumsum() - net.iloc[0]
actual = hhs - hhs.iloc[0]
fig, ax = plt.subplots(figsize=(10, 3.8))
ax.plot(cum.index, cum, color=T["amber"], linewidth=2.2, label="Running total of transfers minus discharges")
ax.plot(actual.index, actual, color=T["line"], linewidth=2.2, label="Actual change in HHS care")
ax.axhline(0, color=T["gray"], linewidth=0.8)
ax.annotate(f"{cum.iloc[-1]:,.0f}", xy=(cum.index[-1], cum.iloc[-1]), xytext=(6, 0), textcoords="offset points", color=T["amber"], va="center")
ax.annotate(f"{actual.iloc[-1]:,.0f}", xy=(actual.index[-1], actual.iloc[-1]), xytext=(6, 0), textcoords="offset points", color=T["line"], va="center")
ax.set_title("The flows in the data do not explain the change in HHS care")
ax.legend(frameon=False, loc="center right")
finish(ax, "Children, change since 12 Jan 2023")
ax.set_xlim(right=cum.index[-1] + pd.Timedelta(days=60))
save(fig, "fig4_flow_reconciliation.png")

# Figure 5: volatility index
vol = rep["volatility_index_14d"]
fig, ax = plt.subplots(figsize=(10, 3.0))
ax.plot(vol.index, vol, color=T["line"], linewidth=1.4)
for y, g in vol.groupby(vol.index.year):
    ax.hlines(g.median(), g.index.min(), g.index.max(), color=T["red"], linestyle="--", linewidth=1.2)
    ax.text(g.index.min() + pd.Timedelta(days=8), g.median() + 0.8, f"median {g.median():.2f}%", color=T["red"], fontsize=8)
top = vol.idxmax()
ax.annotate(f"{vol.max():.1f}% on {top:%d %b %Y}\n(the sharp fall in early 2025)", xy=(top, vol.max()),
            xytext=(top - pd.Timedelta(days=330), vol.max() - 1.2), arrowprops=dict(arrowstyle="-", color=T["muted"]), fontsize=8.5)
ax.set_title("Care Load Volatility Index (14-day standard deviation / mean)")
finish(ax, "%")
save(fig, "fig5_volatility.png")

# Figure 6: forecast backtest
res = backtest(df)
summary = summarize_backtest(res)
fig, ax = plt.subplots(figsize=(7.2, 3.4))
names = {"naive": "Naive (last value)", "avg14": "14-day average", "trend": "Linear trend", "damped_trend": "Damped trend"}
colors = {"naive": T["gray"], "avg14": T["light_line"], "trend": T["amber"], "damped_trend": T["line"]}
x = np.arange(3)
for i, m in enumerate(["naive", "avg14", "trend", "damped_trend"]):
    vals = summary[summary["method"] == m].sort_values("horizon")["mae"].values
    ax.bar(x + (i - 1.5) * 0.2, vals, width=0.2, color=colors[m], label=names[m])
ax.set_xticks(x, ["7 days ahead", "14 days ahead", "30 days ahead"])
ax.set_title("Forecast error: mean absolute error in children")
ax.legend(frameon=False, fontsize=8)
ax.grid(axis="y", color=T["grid"])
ax.set_axisbelow(True)
save(fig, "fig6_forecast_backtest.png")

# Figure 7: data quality
missing = df[~df["is_reported"]].index.day_name().value_counts().reindex(
    ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"])
r1 = df[df["is_reported"]].groupby(df[df["is_reported"]].index.year)["flag_transfer_gt_custody"].mean() * 100
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.3), gridspec_kw={"wspace": 0.28})
a1.bar([d[:3] for d in missing.index], missing.values, color=[T["red"] if d in ("Friday", "Saturday") else T["gray"] for d in missing.index])
for i, v in enumerate(missing.values):
    a1.text(i, v + 3, int(v), ha="center", fontsize=8)
a1.set_title("Unreported days by weekday", fontsize=10)
a2.bar([str(y) for y in r1.index], r1.values, color=T["amber"])
for i, v in enumerate(r1.values):
    a2.text(i, v + 0.4, f"{v:.1f}%", ha="center", fontsize=8)
a2.set_title("Reports where transfers exceed custody (%)", fontsize=10)
for a in (a1, a2):
    a.grid(axis="y", color=T["grid"])
    a.set_axisbelow(True)
save(fig, "fig7_data_quality.png")

# Figure 8: average daily flows by year
flows = rep.groupby(rep.index.year)[["apprehended", "cbp_transferred", "hhs_discharged"]].mean().astype(float)
fig, ax = plt.subplots(figsize=(7.2, 3.3))
x = np.arange(len(flows))
for i, (col, label, color) in enumerate([("apprehended", "Apprehended", T["amber"]), ("cbp_transferred", "Transferred to HHS", T["line"]),
                                         ("hhs_discharged", "Discharged to sponsors", T["green"])]):
    ax.bar(x + (i - 1) * 0.26, flows[col], width=0.26, color=color, label=label)
    for xi, v in zip(x + (i - 1) * 0.26, flows[col]):
        ax.text(xi, v + 4, f"{v:.0f}", ha="center", fontsize=8)
ax.set_xticks(x, [str(y) for y in flows.index])
ax.set_title("Average children per reported day")
ax.legend(frameon=False, fontsize=8)
ax.grid(axis="y", color=T["grid"])
ax.set_axisbelow(True)
save(fig, "fig8_daily_flows.png")
summary.round(2).to_csv(OUT / "forecast_backtest_summary.csv", index=False)
