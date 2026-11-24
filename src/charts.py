"""Plotly charts for the dashboard (pure functions: data in, figure out).

Every chart takes an optional `theme` name (see src/themes.py), so the same chart
can be drawn in each look of the dashboard.
"""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.metrics import list_flag_windows
from src.themes import DEFAULT_THEME, get_theme
from src.trends import summarize_by_period

GRANULARITY_LABELS = {"D": "Daily", "W": "Weekly average", "M": "Monthly average"}


def _style(fig, T, height=420):
    """The look shared by every chart."""
    fig.update_layout(
        template=T["template"],
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        hovermode="x unified",
        hoverlabel=dict(bgcolor=T["panel"], bordercolor=T["rule"], font=dict(color=T["ink"])),
        margin=dict(l=10, r=10, t=60, b=10),
        legend=dict(orientation="h", y=-0.12, x=0, font=dict(color=T["ink"])),
        font=dict(family="Inter, Segoe UI, Roboto, Arial, sans-serif", color=T["ink"]),
        title=dict(x=0.0, font=dict(size=18, color=T["ink"])),
    )
    fig.update_xaxes(showgrid=False, linecolor=T["grid"], zerolinecolor=T["grid"], tickfont=dict(color=T["muted"]))
    fig.update_yaxes(gridcolor=T["grid"], zerolinecolor=T["grid"], tickfont=dict(color=T["muted"]))
    return fig


def _in_range(df, start, end):
    part = df.loc[start:end]
    return part[part["is_reported"]]


def _clipped_windows(df, flag_col, start, end):
    """Flag windows that overlap the chosen range, cut to the range."""
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    clipped = []
    for _, w in list_flag_windows(df, flag_col).iterrows():
        w_start, w_end = pd.Timestamp(w["start"]), pd.Timestamp(w["end"])
        if w_end < s or w_start > e:
            continue
        clipped.append((max(w_start, s), min(w_end, e)))
    return clipped


def _legend_square(fig, name, color):
    """vrect shapes have no legend entry, so add an invisible point that has one."""
    fig.add_trace(go.Scatter(
        x=[None], y=[None], mode="markers", name=name,
        marker=dict(size=12, color=color, symbol="square", opacity=0.45),
    ))


def _summary(df, start, end, granularity):
    """Averages per period for the chosen range (edge periods use only in-range reports)."""
    return summarize_by_period(df.loc[start:end], granularity)


# ---------------------------------------------------------------------------
# Detail charts
# ---------------------------------------------------------------------------

def load_overview_chart(df, start, end, granularity="D", show_daily=True,
                        show_7d=True, show_14d=True, show_windows=True, theme=DEFAULT_THEME):
    """Total System Load with rolling averages and strain/relief windows (with a legend)."""
    T = get_theme(theme)
    fig = go.Figure()
    if granularity == "D":
        part = _in_range(df, start, end)
        if show_daily:
            fig.add_trace(go.Scatter(
                x=part.index, y=part["total_system_load"].astype(float), mode="lines",
                name="Daily total load", line=dict(color=T["gray"], width=1.5)))
        if show_7d:
            fig.add_trace(go.Scatter(
                x=part.index, y=part["load_avg_7d"], mode="lines",
                name="7-day average", line=dict(color=T["light_line"], width=2)))
        if show_14d:
            fig.add_trace(go.Scatter(
                x=part.index, y=part["load_avg_14d"], mode="lines",
                name="14-day average", line=dict(color=T["line"], width=3)))
    else:
        t = _summary(df, start, end, granularity)
        fig.add_trace(go.Scatter(
            x=t.index, y=t["total_system_load"], mode="lines+markers",
            name=GRANULARITY_LABELS[granularity],
            line=dict(color=T["line"], width=3), marker=dict(size=5)))
    if show_windows:
        for flag_col, color, label in [("strain_flag", T["red"], "Strain window"),
                                       ("relief_flag", T["green"], "Relief window")]:
            windows = _clipped_windows(df, flag_col, start, end)
            for w_start, w_end in windows:
                fig.add_vrect(x0=w_start, x1=w_end, fillcolor=color, opacity=T["band_opacity"] + 0.02,
                              layer="below", line_width=0)
            if windows:
                _legend_square(fig, label, color)
    fig.update_layout(title="Total system load (CBP custody + HHS care)",
                      yaxis_title="Children under care")
    return _style(fig, T)


def cbp_hhs_chart(df, start, end, granularity="D", theme=DEFAULT_THEME):
    """CBP and HHS in two panels (their sizes differ about 40 times)."""
    T = get_theme(theme)
    part = _summary(df, start, end, granularity)
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.12,
        subplot_titles=("HHS care: children in care shelters",
                        "CBP custody: children held at the border"))
    fig.add_trace(go.Scatter(
        x=part.index, y=part["hhs_care"].astype(float), mode="lines", name="HHS care",
        line=dict(color=T["line"], width=2), fill="tozeroy",
        fillcolor=_rgba(T["line"], 0.14)), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=part.index, y=part["cbp_custody"].astype(float), mode="lines", name="CBP custody",
        line=dict(color=T["amber"], width=2), fill="tozeroy",
        fillcolor=_rgba(T["amber"], 0.16)), row=2, col=1)
    fig.update_layout(showlegend=False)
    fig.update_annotations(font=dict(color=T["ink"], size=14))
    return _style(fig, T, height=560)


def cbp_share_chart(df, start, end, theme=DEFAULT_THEME):
    """CBP's share of all children under care, with a 14-day average."""
    T = get_theme(theme)
    part = _in_range(df, start, end)
    cbp = part["cbp_custody"].astype(float)
    total = part["total_system_load"].astype(float)
    share = cbp / total * 100
    smooth = share.rolling("14D", min_periods=3).mean()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=share.index, y=share, mode="lines", name="Daily share",
                             line=dict(color=T["gray"], width=1.5)))
    fig.add_trace(go.Scatter(x=smooth.index, y=smooth, mode="lines", name="14-day average",
                             line=dict(color=T["amber"], width=3)))
    fig.update_layout(title="CBP custody as a share of all children under care",
                      yaxis_title="% of total")
    return _style(fig, T, height=340)


def net_intake_chart(df, start, end, granularity="W", theme=DEFAULT_THEME):
    """Average net intake per reported day: more in than out, or more out than in."""
    T = get_theme(theme)
    t = _summary(df, start, end, granularity)
    net = t["net_daily_intake"]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=t.index, y=net.where(net > 0), name="More in than out",
                         marker_color=T["amber"]))
    fig.add_trace(go.Bar(x=t.index, y=net.where(net <= 0), name="More out than in",
                         marker_color=T["light_line"]))
    fig.add_hline(y=0, line_color=T["gray"], line_width=1)
    fig.update_layout(
        barmode="overlay",
        title=f"Net intake: transfers into HHS minus discharges ({GRANULARITY_LABELS[granularity].lower()})",
        yaxis_title="Children per reported day")
    return _style(fig, T, height=360)


def cumulative_chart(df, start, end, theme=DEFAULT_THEME):
    """Running total of net intake vs the real change in HHS care, both starting at 0."""
    T = get_theme(theme)
    part = _in_range(df, start, end)
    net = part["net_daily_intake"].astype(float)
    cumulative = net.cumsum() - net.iloc[0]
    hhs = part["hhs_care"].astype(float)
    actual = hhs - hhs.iloc[0]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=part.index, y=cumulative, mode="lines",
                             name="Running total of net intake (transfers - discharges)",
                             line=dict(color=T["amber"], width=3)))
    fig.add_trace(go.Scatter(x=part.index, y=actual, mode="lines",
                             name="Actual change in HHS care",
                             line=dict(color=T["line"], width=3)))
    fig.add_hline(y=0, line_color=T["gray"], line_width=1)
    fig.update_layout(title="Do the flows explain the change in HHS care?",
                      yaxis_title="Children, change since start of range")
    return _style(fig, T, height=380)


def backlog_chart(df, start, end, theme=DEFAULT_THEME):
    """HHS care line with the reports flagged as sustained backlog (two definitions)."""
    T = get_theme(theme)
    part = _in_range(df, start, end)
    hhs = part["hhs_care"].astype(float)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=part.index, y=hhs, mode="lines", name="HHS care",
                             line=dict(color=T["gray"], width=2)))
    for col, label, color in [("backlog_flag_care", "HHS care rising 5+ reports in a row", T["line"]),
                              ("backlog_flag_intake", "Net intake positive 5+ reports in a row", T["amber"])]:
        flagged = part[part[col].fillna(False).astype(bool)]
        fig.add_trace(go.Scatter(x=flagged.index, y=flagged["hhs_care"].astype(float), mode="markers",
                                 name=label, marker=dict(size=7, color=color)))
    fig.update_layout(title="Sustained backlog: two ways of measuring it", yaxis_title="Children in HHS care")
    return _style(fig, T, height=380)


def _rgba(hex_color, alpha):
    """'#RRGGBB' -> 'rgba(r,g,b,alpha)' (used for soft fills under lines)."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


# ---------------------------------------------------------------------------
# Story-style charts
# ---------------------------------------------------------------------------

def _end_label(fig, series, text, color):
    """A direct label just right of the last point of a line (instead of a legend)."""
    last = series.dropna()
    if last.empty:
        return
    fig.add_annotation(
        x=last.index[-1], y=last.iloc[-1], text=f"{text}<br><b>{last.iloc[-1]:,.0f}</b>",
        showarrow=False, xanchor="left", xshift=8, align="left",
        font=dict(color=color, size=12))


def story_chart(df, start, end, granularity="D", show_daily=True, show_7d=False,
                show_14d=True, show_windows=True, theme=DEFAULT_THEME):
    """The hero chart: one line that tells the story, labelled directly on the chart.

    No legend: lines are labelled at their right end, the peak is annotated, and
    long strain and relief windows are named on the shaded bands.
    """
    T = get_theme(theme)
    fig = go.Figure()
    if granularity == "D":
        part = _in_range(df, start, end)
        daily = part["total_system_load"].astype(float)
        peak_series = daily
        only_daily = show_daily and not (show_7d or show_14d)
        if show_daily:
            fig.add_trace(go.Scatter(
                x=daily.index, y=daily, mode="lines", name="Daily",
                line=dict(color=T["gray"], width=1.3),
                hovertemplate="%{x|%d %b %Y}: %{y:,.0f}<extra>daily</extra>"))
            if only_daily:
                _end_label(fig, daily, "Daily", T["muted"])
        if show_7d:
            fig.add_trace(go.Scatter(
                x=part.index, y=part["load_avg_7d"], mode="lines", name="7-day average",
                line=dict(color=T["light_line"], width=2),
                hovertemplate="%{x|%d %b %Y}: %{y:,.0f}<extra>7-day avg</extra>"))
            _end_label(fig, part["load_avg_7d"], "7-day avg", T["light_line"])
        if show_14d:
            fig.add_trace(go.Scatter(
                x=part.index, y=part["load_avg_14d"], mode="lines", name="14-day average",
                line=dict(color=T["line"], width=3.2),
                hovertemplate="%{x|%d %b %Y}: %{y:,.0f}<extra>14-day avg</extra>"))
            _end_label(fig, part["load_avg_14d"], "14-day avg", T["line"])
    else:
        t = _summary(df, start, end, granularity)
        peak_series = t["total_system_load"]
        label = GRANULARITY_LABELS[granularity].lower()
        fig.add_trace(go.Scatter(
            x=t.index, y=peak_series, mode="lines+markers", name=label,
            line=dict(color=T["line"], width=3.2), marker=dict(size=5),
            hovertemplate="%{x|%d %b %Y}: %{y:,.0f}<extra>" + label + "</extra>"))
        _end_label(fig, peak_series, label, T["line"])

    # peak annotation
    clean = peak_series.dropna()
    if not clean.empty:
        peak_x, peak_v = clean.idxmax(), clean.max()
        span = max((pd.Timestamp(end) - pd.Timestamp(start)).days, 1)
        position = (peak_x - pd.Timestamp(start)).days / span
        ax = 55 if position < 0.12 else (-55 if position > 0.88 else 0)
        if granularity == "D":
            peak_text = f"Peak <b>{peak_v:,.0f}</b><br>{peak_x:%d %b %Y}"
        elif granularity == "W":
            peak_text = f"Highest week <b>{peak_v:,.0f}</b><br>week of {peak_x:%d %b %Y}"
        else:
            peak_text = f"Highest month <b>{peak_v:,.0f}</b><br>{peak_x:%b %Y}"
        fig.add_annotation(
            x=peak_x, y=peak_v, text=peak_text,
            showarrow=True, arrowhead=0, arrowwidth=1, arrowcolor=T["muted"],
            ax=ax, ay=-42, font=dict(size=12, color=T["ink"]))

    # strain / relief windows, named on the chart when long enough to read
    if show_windows:
        for flag_col, color, label in [("strain_flag", T["red"], "STRAIN"),
                                       ("relief_flag", T["green"], "RELIEF")]:
            for w_start, w_end in _clipped_windows(df, flag_col, start, end):
                fig.add_vrect(x0=w_start, x1=w_end, fillcolor=color, opacity=T["band_opacity"],
                              layer="below", line_width=0)
                if (w_end - w_start).days >= 30:
                    fig.add_annotation(
                        x=w_start + (w_end - w_start) / 2, y=1.0, yref="paper", yanchor="bottom",
                        text=f"<b>{label}</b>", showarrow=False, font=dict(color=color, size=11))

    _style(fig, T, height=440)
    fig.update_layout(showlegend=False, margin=dict(l=10, r=120, t=40, b=10))
    fig.update_yaxes(rangemode="tozero", tickformat=",d")
    return fig


# Layout of the tank diagram (a 100 x 44 drawing)
TANK_BOTTOM, TANK_HEIGHT, ARROW_Y = 6.0, 28.0, 20.0


def _arrow(fig, x0, x1, thickness, color):
    """A block arrow whose thickness stands for a flow. Returns its half-height."""
    half = thickness / 2
    head_half = max(half + 1.4, 2.2)
    shaft_end = x1 - 3.2
    path = (f"M {x0},{ARROW_Y - half} L {shaft_end},{ARROW_Y - half} L {shaft_end},{ARROW_Y - head_half} "
            f"L {x1},{ARROW_Y} L {shaft_end},{ARROW_Y + head_half} L {shaft_end},{ARROW_Y + half} "
            f"L {x0},{ARROW_Y + half} Z")
    fig.add_shape(type="path", path=path, fillcolor=color, line_width=0, name="flow_arrow")
    return head_half


def _tank(fig, T, x0, x1, frac, frac_start, color):
    """A tank outline, filled to `frac` of its height, with a dotted line at the start level."""
    frac = min(max(frac, 0.0), 1.0)
    frac_start = min(max(frac_start, 0.0), 1.0)
    fig.add_shape(type="rect", x0=x0, x1=x1, y0=TANK_BOTTOM, y1=TANK_BOTTOM + TANK_HEIGHT * frac,
                  fillcolor=color, opacity=0.85, line_width=0, name="tank_fill")
    fig.add_shape(type="rect", x0=x0, x1=x1, y0=TANK_BOTTOM, y1=TANK_BOTTOM + TANK_HEIGHT,
                  fillcolor="rgba(0,0,0,0)", line=dict(color=T["ink"], width=2), name="tank_outline")
    if abs(frac - frac_start) > 0.02:
        y = TANK_BOTTOM + TANK_HEIGHT * frac_start
        fig.add_shape(type="line", x0=x0 - 1.0, x1=x1 + 1.0, y0=y, y1=y,
                      line=dict(color=T["ink"], width=1.5, dash="dot"), name="tank_start")
        fig.add_annotation(x=x1 - 0.8, y=y + 1.3, text="start of range", showarrow=False,
                           xanchor="right", font=dict(size=10, color=T["muted"]))


def tank_diagram(df, start, end, theme=DEFAULT_THEME):
    """Two tanks and three flows: how full each tank is, and how fast children move.

    Tank fill = the level on the last day of the range, compared with that tank's own
    historical peak. Arrow thickness = average children per reported day; the widest
    possible arrow equals the highest monthly average flow in the data.
    """
    T = get_theme(theme)
    part = _in_range(df, start, end)
    fig = go.Figure()
    if part.empty:
        fig.add_annotation(x=50, y=22, text="No reported days in this range", showarrow=False,
                           font=dict(color=T["ink"]))
    else:
        full = df[df["is_reported"]]
        monthly = summarize_by_period(df, "M")
        ref = float(monthly[["apprehended", "cbp_transferred", "hhs_discharged"]].max().max()) or 1.0
        flows = {
            "arrive": float(part["apprehended"].astype(float).mean()),
            "transfer": float(part["cbp_transferred"].astype(float).mean()),
            "discharge": float(part["hhs_discharged"].astype(float).mean()),
        }
        thickness = {k: 1.2 + 8.0 * min(v / ref, 1.2) for k, v in flows.items()}
        cbp, hhs = part["cbp_custody"].astype(float), part["hhs_care"].astype(float)
        cbp_peak = float(full["cbp_custody"].astype(float).max())
        hhs_peak = float(full["hhs_care"].astype(float).max())
        cbp_frac, hhs_frac = cbp.iloc[-1] / cbp_peak, hhs.iloc[-1] / hhs_peak

        spec = [("arrive", 1, 22, "arrive in CBP custody"),
                ("transfer", 42, 60, "transferred to HHS care"),
                ("discharge", 80, 99, "placed with sponsors")]
        for key, x0, x1, caption in spec:
            head_half = _arrow(fig, x0, x1, thickness[key], T["arrow"])
            mid = (x0 + x1) / 2
            fig.add_annotation(x=mid, y=ARROW_Y + head_half + 3.2, showarrow=False,
                               text=f"<b>{flows[key]:,.0f}</b> per day", font=dict(size=14, color=T["ink"]))
            fig.add_annotation(x=mid, y=ARROW_Y - head_half - 2.6, showarrow=False,
                               text=caption, font=dict(size=11, color=T["muted"]))

        _tank(fig, T, 24, 40, cbp_frac, cbp.iloc[0] / cbp_peak, T["amber"])
        _tank(fig, T, 62, 78, hhs_frac, hhs.iloc[0] / hhs_peak, T["line"])
        top = TANK_BOTTOM + TANK_HEIGHT + 3.0
        for x_mid, title, value, frac, peak in [(32, "CBP custody", cbp.iloc[-1], cbp_frac, cbp_peak),
                                                 (70, "HHS care", hhs.iloc[-1], hhs_frac, hhs_peak)]:
            fig.add_annotation(x=x_mid, y=top, text=f"<b>{title}</b>", showarrow=False,
                               font=dict(size=14, color=T["ink"]))
            fig.add_annotation(x=x_mid, y=TANK_BOTTOM - 3.4, showarrow=False, font=dict(size=12, color=T["ink"]),
                               text=f"<b>{value:,.0f}</b> children<br><span style='color:{T['muted']}'>"
                                    f"{frac * 100:.0f}% of its peak ({peak:,.0f})</span>")

    _style(fig, T, height=360)
    fig.update_layout(showlegend=False, hovermode=False, margin=dict(l=10, r=10, t=10, b=10))
    fig.update_xaxes(visible=False, range=[0, 100], fixedrange=True)
    fig.update_yaxes(visible=False, range=[-1, 42], fixedrange=True)
    return fig


WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]


def calendar_heatmap(df, start, end, theme=DEFAULT_THEME):
    """Every reported day as a tile: columns are weeks, rows are weekdays, darker = more children.

    Unreported days stay blank, so the Sunday-to-Thursday reporting pattern is visible.
    Colours are scaled to the whole history, so ranges can be compared fairly.
    """
    T = get_theme(theme)
    part = _in_range(df, start, end)
    full = df[df["is_reported"]]["total_system_load"].astype(float)
    idx = part.index
    table = pd.DataFrame({
        "week": idx.to_period("W-SAT").start_time,
        "dow": (idx.dayofweek + 1) % 7,                       # Sunday = 0
        "load": part["total_system_load"].astype(float).values,
        "label": idx.strftime("%a %d %b %Y"),
    })
    z = table.pivot(index="dow", columns="week", values="load").reindex(range(7))
    text = table.pivot(index="dow", columns="week", values="label").reindex(range(7))
    weeks = pd.date_range(z.columns.min(), z.columns.max(), freq="7D")
    z, text = z.reindex(columns=weeks), text.reindex(columns=weeks)

    fig = go.Figure(go.Heatmap(
        z=z.values, x=weeks, y=WEEKDAYS, text=text.fillna("").values,
        zmin=float(full.min()), zmax=float(full.max()), xgap=1, ygap=1, hoverongaps=False,
        colorscale=T["heat"],
        hovertemplate="%{text}<br><b>%{z:,.0f}</b> children<extra></extra>",
        colorbar=dict(title=dict(text="children"), thickness=10, len=0.9,
                      tickfont=dict(color=T["muted"]))))
    span_days = (pd.Timestamp(end) - pd.Timestamp(start)).days
    dtick = "M3" if span_days > 600 else ("M1" if span_days > 200 else None)
    _style(fig, T, height=270)
    fig.update_layout(hovermode="closest", margin=dict(l=10, r=10, t=10, b=10))
    fig.update_xaxes(tickformat="%b %Y", dtick=dtick)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig