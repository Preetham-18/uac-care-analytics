import sys
from pathlib import Path

import pytest

from src.charts import calendar_heatmap, story_chart, tank_diagram
from src.themes import DEFAULT_THEME, THEMES, get_theme

from test_charts import make_df

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from style import build_css  # noqa: E402


def test_every_theme_defines_the_same_keys():
    reference = set(THEMES[DEFAULT_THEME])
    for name, theme in THEMES.items():
        assert set(theme) == reference, name


def test_unknown_theme_falls_back_to_the_default():
    assert get_theme("No such theme") == THEMES[DEFAULT_THEME]


def test_heat_scales_run_from_zero_to_one():
    for name, theme in THEMES.items():
        stops = [s[0] for s in theme["heat"]]
        assert stops[0] == 0 and stops[-1] == 1 and stops == sorted(stops), name


def test_tiles_theme_has_enough_colours_for_the_number_strip():
    for name, theme in THEMES.items():
        if theme["stat_style"] == "tiles":
            assert len(theme["tiles"]) >= 5, name


@pytest.mark.parametrize("name", list(THEMES))
def test_story_chart_uses_the_theme_line_colour(name):
    fig = story_chart(make_df(), "2024-01-01", "2024-01-20", theme=name)
    line_traces = [t for t in fig.data if t.line.width and t.line.width > 3]
    assert line_traces[0].line.color == THEMES[name]["line"]


@pytest.mark.parametrize("name", list(THEMES))
def test_tank_arrows_use_the_theme_arrow_colour(name):
    fig = tank_diagram(make_df(), "2024-01-01", "2024-01-20", theme=name)
    arrows = [s for s in fig.layout.shapes if s.name == "flow_arrow"]
    assert all(a.fillcolor == THEMES[name]["arrow"] for a in arrows)


@pytest.mark.parametrize("name", list(THEMES))
def test_heatmap_uses_the_theme_colour_scale(name):
    fig = calendar_heatmap(make_df(), "2024-01-01", "2024-01-20", theme=name)
    drawn = [[float(a), b] for a, b in fig.data[0].colorscale]
    assert drawn == [[float(a), b] for a, b in THEMES[name]["heat"]]


def test_the_page_css_follows_the_theme():
    pop, dark = build_css("Pop"), build_css("Control room")
    assert "stats-tiles" in pop and THEMES["Pop"]["tiles"][0] in pop
    assert THEMES["Control room"]["paper"] in dark
    assert THEMES["Control room"]["paper"] not in pop