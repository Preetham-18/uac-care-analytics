"""Colour themes for the dashboard. Pure data, so the charts and the page CSS stay in sync."""

THEMES = {
    # Warm paper, serif headlines, one deep-teal data colour
    "Editorial": {
        "paper": "#FBF8F3", "panel": "#F1ECE2", "side": "#F1ECE2",
        "ink": "#1F2933", "muted": "#6B7280", "rule": "#D9D2C3", "accent": "#0B5C7A",
        "line": "#0B5C7A", "light_line": "#7FB4C9", "gray": "#C9CED6",
        "red": "#B5382C", "green": "#3E7F5B", "amber": "#D9822B",
        "grid": "#E5E0D6", "arrow": "#6B7280", "band_opacity": 0.11,
        "template": "plotly_white",
        "heat": [[0, "#E2D9C6"], [0.25, "#BFD8E2"], [0.5, "#6FA8C0"], [0.75, "#2C7A9C"], [1, "#0B3C54"]],
        "font_display": "'Source Serif 4', Georgia, 'Times New Roman', serif",
        "font_numbers": "'Source Serif 4', Georgia, 'Times New Roman', serif",
        "stat_style": "rules",
        "tiles": [],
    },
    # Dark monitoring screen: cyan data, glowing strain
    "Control room": {
        "paper": "#0B1320", "panel": "#121E30", "side": "#0A101B",
        "ink": "#E6EDF5", "muted": "#8CA0B8", "rule": "#25364D", "accent": "#3DD6F5",
        "line": "#3DD6F5", "light_line": "#5B8DEF", "gray": "#3A4C63",
        "red": "#FF5C6C", "green": "#3DDC97", "amber": "#FFB347",
        "grid": "#1E2D43", "arrow": "#4F6785", "band_opacity": 0.16,
        "template": "plotly_dark",
        "heat": [[0, "#16243A"], [0.3, "#4B3A7A"], [0.6, "#C2417B"], [0.85, "#FF8C42"], [1, "#FFE29A"]],
        "font_display": "'Inter', 'Segoe UI', Arial, sans-serif",
        "font_numbers": "'JetBrains Mono', 'IBM Plex Mono', Consolas, 'Courier New', monospace",
        "stat_style": "panels",
        "tiles": [],
    },
    # Bold violet and coral, solid colour tiles for the numbers
    "Pop": {
        "paper": "#F6F3FF", "panel": "#FFFFFF", "side": "#E9E3FF",
        "ink": "#1B1340", "muted": "#5F5A82", "rule": "#D4CCF5", "accent": "#5B3FD9",
        "line": "#5B3FD9", "light_line": "#A99BF0", "gray": "#CFC9EA",
        "red": "#E8364F", "green": "#0FA37F", "amber": "#FF8A1F",
        "grid": "#E4DFF7", "arrow": "#8C7FD0", "band_opacity": 0.14,
        "template": "plotly_white",
        "heat": [[0, "#DCD3FA"], [0.25, "#C0B0FB"], [0.5, "#8F6BF2"], [0.75, "#5B21B6"], [1, "#2B0F6B"]],
        "font_display": "'Poppins', 'Segoe UI', Arial, sans-serif",
        "font_numbers": "'Poppins', 'Segoe UI', Arial, sans-serif",
        "stat_style": "tiles",
        "tiles": ["#5B3FD9", "#E8364F", "#0FA37F", "#FF8A1F", "#1B1340"],
    },
}

DEFAULT_THEME = "Editorial"


def get_theme(name):
    """Return the colour set for a theme name (unknown names fall back to the default)."""
    return THEMES.get(name, THEMES[DEFAULT_THEME])