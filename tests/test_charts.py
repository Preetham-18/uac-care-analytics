import numpy as np
import pandas as pd

from src.charts import (backlog_chart, cbp_hhs_chart, cbp_share_chart, cumulative_chart,
                        load_overview_chart, net_intake_chart)


def make_df():
    idx = pd.date_range("2024-01-01", "2024-01-20", freq="D", name="date")
    n = len(idx)
    df = pd.DataFrame(index=idx)
    df["cbp_custody"] = pd.array([10] * n, dtype="Int64")
    df["hhs_care"] = pd.array([90 + i for i in range(n)], dtype="Int64")
    df["total_system_load"] = df["cbp_custody"] + df["hhs_care"]
    df["apprehended"] = pd.array([5] * n, dtype="Int64")
    df["cbp_transferred"] = pd.array([4] * n, dtype="Int64")
    df["hhs_discharged"] = pd.array([3, 5] * (n // 2), dtype="Int64")
    df["net_daily_intake"] = df["cbp_transferred"] - df["hhs_discharged"]     # +1, -1, +1, -1 ...
    df["load_avg_7d"] = 100.0
    df["load_avg_14d"] = 100.0
    df["is_reported"] = True
    strain = [False] * n
    for i in range(5, 10):          # Jan 6 to Jan 10
        strain[i] = True
    df["strain_flag"] = pd.array(strain, dtype="boolean")
    df["relief_flag"] = pd.array([False] * n, dtype="boolean")
    df["backlog_flag_intake"] = pd.array([False] * 17 + [True] * 3, dtype="boolean")
    df["backlog_flag_care"] = pd.array([True] * 4 + [False] * 16, dtype="boolean")
    return df


def test_each_strain_window_becomes_one_shaded_band():
    fig = load_overview_chart(make_df(), "2024-01-01", "2024-01-20")
    assert len(fig.layout.shapes) == 1


def test_windows_can_be_switched_off():
    fig = load_overview_chart(make_df(), "2024-01-01", "2024-01-20", show_windows=False)
    assert len(fig.layout.shapes) == 0


def test_each_layer_can_be_switched_off():
    df = make_df()
    all_on = load_overview_chart(df, "2024-01-01", "2024-01-20", show_windows=False)
    no_7d = load_overview_chart(df, "2024-01-01", "2024-01-20", show_7d=False, show_windows=False)
    only_14d = load_overview_chart(df, "2024-01-01", "2024-01-20", show_daily=False,
                                   show_7d=False, show_windows=False)
    assert (len(all_on.data), len(no_7d.data), len(only_14d.data)) == (3, 2, 1)


def test_weekly_view_draws_one_point_per_week_and_no_rolling_lines():
    fig = load_overview_chart(make_df(), "2024-01-01", "2024-01-20", granularity="W",
                              show_windows=False)
    assert len(fig.data) == 1
    assert len(fig.data[0].x) == 3          # Sunday-start weeks: Dec 31, Jan 7, Jan 14


def test_band_is_cut_to_the_chosen_range():
    fig = load_overview_chart(make_df(), "2024-01-08", "2024-01-20")
    assert pd.Timestamp(fig.layout.shapes[0].x0) == pd.Timestamp("2024-01-08")


def test_window_outside_range_is_not_drawn():
    fig = load_overview_chart(make_df(), "2024-01-12", "2024-01-20")
    assert len(fig.layout.shapes) == 0


def test_cbp_hhs_chart_has_one_panel_each():
    fig = cbp_hhs_chart(make_df(), "2024-01-01", "2024-01-20")
    assert len(fig.data) == 2
    assert fig.data[0].y[0] == 90 and fig.data[1].y[0] == 10


def test_cbp_hhs_chart_monthly_has_one_point():
    fig = cbp_hhs_chart(make_df(), "2024-01-01", "2024-01-20", granularity="M")
    assert len(fig.data[0].x) == 1


def test_cbp_share_is_cbp_over_total():
    fig = cbp_share_chart(make_df(), "2024-01-01", "2024-01-20")
    assert np.isclose(fig.data[0].y[0], 10.0)


def test_net_intake_bars_are_split_by_direction():
    fig = net_intake_chart(make_df(), "2024-01-01", "2024-01-20", granularity="D")
    more_in, more_out = fig.data[0].y, fig.data[1].y
    assert more_in[0] == 1 and np.isnan(more_in[1])
    assert more_out[1] == -1 and np.isnan(more_out[0])


def test_cumulative_and_actual_both_start_at_zero():
    fig = cumulative_chart(make_df(), "2024-01-01", "2024-01-20")
    assert fig.data[0].y[0] == 0 and fig.data[1].y[0] == 0
    assert fig.data[1].y[-1] == 19          # hhs_care rose by 1 per day over 19 days


def test_backlog_chart_marks_only_flagged_reports():
    fig = backlog_chart(make_df(), "2024-01-01", "2024-01-20")
    assert len(fig.data[1].x) == 4          # care-based flags
    assert len(fig.data[2].x) == 3          # intake-based flags