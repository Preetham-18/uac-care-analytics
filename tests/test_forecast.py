import numpy as np
import pandas as pd
import pytest

from src.forecast import METHODS, _forecast, backtest, summarize_backtest


def make_series(values, start="2024-01-01"):
    idx = pd.date_range(start, periods=len(values), freq="D", name="date")
    return pd.Series(values, index=idx, dtype="float64")


def make_df(values, start="2024-01-01"):
    s = make_series(values, start)
    df = pd.DataFrame({"total_system_load": pd.array(s.values, dtype="Int64")}, index=s.index)
    df["is_reported"] = True
    return df


def test_naive_repeats_the_last_value():
    history = make_series([10, 20, 30])
    assert _forecast(history, history.index[-1], 7, "naive") == 30


def test_trend_extends_a_straight_line_exactly():
    history = make_series([100 + 2 * i for i in range(28)])           # +2 children per day
    last = history.iloc[-1]
    assert _forecast(history, history.index[-1], 10, "trend") == pytest.approx(last + 20)


def test_damped_trend_goes_half_as_far_as_the_trend():
    history = make_series([100 + 2 * i for i in range(28)])
    last = history.iloc[-1]
    assert _forecast(history, history.index[-1], 10, "damped_trend") == pytest.approx(last + 10)


def test_unknown_method_is_rejected():
    history = make_series([1, 2, 3, 4, 5, 6])
    with pytest.raises(ValueError):
        _forecast(history, history.index[-1], 7, "magic")


def test_backtest_on_a_straight_line_is_perfect_for_the_trend_method():
    df = make_df([100 + 3 * i for i in range(120)])
    res = backtest(df, horizons=(7,), start="2024-02-15")
    trend = res[res["method"] == "trend"]
    assert trend["error"].abs().max() < 1e-6
    naive = res[res["method"] == "naive"]
    assert naive["error"].abs().mean() > 15                           # naive misses 7 days x 3 per day


def test_forecasts_never_use_data_after_the_origin():
    values = [100 + (i % 7) * 5 for i in range(120)]
    df = make_df(values)
    altered = make_df(values[:80] + [9999] * 40)                      # change only the future
    a = backtest(df, horizons=(7,), start="2024-02-15")
    b = backtest(altered, horizons=(7,), start="2024-02-15")
    origin = pd.Timestamp("2024-02-25")                               # 56 days in: target still before the change
    fa = a[(a["origin"] == origin) & (a["method"] == "trend")]["forecast"].iloc[0]
    fb = b[(b["origin"] == origin) & (b["method"] == "trend")]["forecast"].iloc[0]
    assert fa == fb


def test_summary_has_one_row_per_horizon_and_method():
    df = make_df([100 + (i % 5) for i in range(120)])
    table = summarize_backtest(backtest(df, horizons=(7, 14), start="2024-02-15"))
    assert len(table) == 2 * len(METHODS)
    assert table.loc[table["method"] == "naive", "beats_naive_pct"].isna().all()
