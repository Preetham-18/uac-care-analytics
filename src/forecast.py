"""A small, honest short-term outlook: simple forecasts and a rolling-origin backtest.

The point is to see whether anything beats "tomorrow looks like today" (the naive
forecast). Every forecast at an origin date uses only reports up to that date.
"""
import numpy as np
import pandas as pd

METHODS = ("naive", "avg14", "trend", "damped_trend")


def _forecast(history, origin, days_ahead, method):
    """Forecast Total System Load `days_ahead` days after `origin` from the reports up to it."""
    last = history.iloc[-1]
    if method == "naive":
        return last
    if method == "avg14":
        window = history[history.index > origin - pd.Timedelta(days=14)]
        return window.mean()
    window = history[history.index > origin - pd.Timedelta(days=28)]
    if len(window) < 5:
        return last
    x = (window.index - origin).days.values.astype(float)
    slope = np.polyfit(x, window.values, 1)[0]            # children per day
    if method == "trend":
        return last + slope * days_ahead
    if method == "damped_trend":
        return last + 0.5 * slope * days_ahead
    raise ValueError(f"unknown method: {method}")


def backtest(df, horizons=(7, 14, 30), start="2023-03-01"):
    """Rolling-origin backtest. Returns one row per (origin, horizon, method) with the error."""
    reported = df[df["is_reported"]]["total_system_load"].astype("float64")
    dates = reported.index
    rows = []
    for origin in dates[dates >= pd.Timestamp(start)]:
        history = reported[reported.index <= origin]
        for h in horizons:
            target_pos = dates.searchsorted(origin + pd.Timedelta(days=h))
            if target_pos >= len(dates):
                continue
            target = dates[target_pos]
            if (target - origin).days > h + 3:            # skip origins right before a long reporting gap
                continue
            days_ahead = (target - origin).days
            actual = reported.loc[target]
            for method in METHODS:
                forecast = _forecast(history, origin, days_ahead, method)
                rows.append({"origin": origin, "horizon": h, "method": method,
                             "actual": actual, "forecast": forecast, "error": forecast - actual})
    return pd.DataFrame(rows)


def summarize_backtest(results):
    """MAE, MAPE and the share of origins in which each method beats the naive forecast."""
    results = results.assign(abs_error=results["error"].abs(),
                             pct_error=results["error"].abs() / results["actual"] * 100)
    table = results.groupby(["horizon", "method"]).agg(
        mae=("abs_error", "mean"), mape=("pct_error", "mean"), n=("abs_error", "size")).reset_index()
    naive = results[results["method"] == "naive"].set_index(["origin", "horizon"])["abs_error"]
    wins = []
    for (h, m), g in results.groupby(["horizon", "method"]):
        base = naive.loc[list(zip(g["origin"], g["horizon"]))].values
        wins.append(((g["abs_error"].values < base).mean() * 100) if m != "naive" else np.nan)
    table["beats_naive_pct"] = wins
    return table
