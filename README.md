# UAC Care System Analytics

[![Python](https://img.shields.io/badge/Python-3.10%2B-0B5C7A)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B)](https://streamlit.io/)
[![Tests](https://img.shields.io/badge/tests-81%20passing-3E7F5B)](#tests)
[![License: MIT](https://img.shields.io/badge/License-MIT-lightgrey)](LICENSE)

**A healthcare-capacity analytics framework for the care of unaccompanied children, tracking the load on CBP custody and HHS care from daily reporting, 2023 to 2025.**
Built as Project 1 of the Unified Mentor data analytics internship.

| | |
|---|---|
| **Live dashboard** | [uac-care-dashboard.app](([https://uac-care-dashboard.streamlit.app/]([url](https://uac-care-dashboard.streamlit.app/))))  |
| **Research paper** | [reports/UAC_Care_Analytics_Research_Paper.pdf](reports/UAC_Care_Analytics_Research_Paper.pdf) |
| **Executive summary** | [reports/UAC_Care_Analytics_Executive_Summary.pdf](reports/UAC_Care_Analytics_Executive_Summary.pdf) |

![Dashboard, Editorial theme](docs/images/dashboard-editorial.png)

## The problem

Both agencies publish daily counts, but nobody was looking at them *together, over time*. Without that, it is hard to answer four questions continuously:

1. How many children are in the system right now (CBP custody + HHS care)?
2. Is more inflow arriving than outflow leaving?
3. When was the system under strain, and when did it get relief?
4. Is the load sustainable?

Picture two water tanks in a row. Children arrive in the first tank (CBP), move to the second (HHS), and leave to sponsors. If more flows in than out, the level rises. This project measures the level, the flows, and how long the pressure lasts.

## Key findings

- **Load peaked, then fell sharply.** Total children under care rose from 6,619 (Jan 2023) to **11,762 on 20 Dec 2023**, then fell to **2,502** by 21 Dec 2025, 79% below the peak.
- **One long strain period.** Sustained strain ran from 8 Aug 2023 to 24 Jan 2024 (112 consecutive reports, 170 days, average load 10,297). Sustained relief began in Feb 2025.
- **The system became steadier.** The median volatility index fell from 2.47% (2023) to 1.71% (2024) and 1.13% (2025).
- **CBP is small but jumpy.** It holds about 2.5% of all children, yet its swings are about twice as large in relative terms as HHS.
- **A data limitation.** Reported transfers and discharges do **not** explain the headcount in 2023 (headcount +4,664 while transfers minus discharges summed to -30,120). The dashboard shows the headcount next to flow-based indicators for this reason.
- **Forecasting.** A rolling-origin backtest shows simple forecasts help about one week ahead and are unreliable beyond about two weeks.

Full details, tables and recommendations are in the [research paper](reports/UAC_Care_Analytics_Research_Paper.pdf).

## Dashboard

| Editorial | Control room | Pop |
|---|---|---|
| ![Editorial](docs/images/dashboard-editorial.png) | ![Control room](docs/images/dashboard-control-room.png) | ![Pop](docs/images/dashboard-pop.png) |

- **Headline that states the finding** for the chosen date range, followed by the five KPIs.
- **Annotated load chart** with the 14-day average, the peak, and named strain and relief bands.
- **Two tanks, three flows**: a diagram of CBP and HHS as tanks filled to their level (compared with each tank's own peak), with arrow thickness showing children per day.
- **Calendar heatmap**: every reported day as a tile, so strain shows up as a dark block and the Sunday to Thursday reporting pattern is visible.
- **Detail tabs**: CBP vs HHS, and net intake and backlog (including a test of whether the flows explain the headcount).
- **Controls**: date range, quick-select buttons (each year, longest strain, longest relief), daily / weekly / monthly view, chart-layer toggles, and three switchable themes.

![Tanks and calendar](docs/images/tank-and-heatmap.png)

## The five KPIs

| KPI | Definition |
|---|---|
| Total Children Under Care | Total system load (CBP custody + HHS care) on the last reported day of the range |
| Net Intake Pressure | Average (transfers into HHS minus discharges) per reported day |
| Care Load Volatility Index | Standard deviation divided by mean of the 14-day window, in percent |
| Backlog Accumulation Rate | Total net intake divided by calendar days in the range |
| Discharge Offset Ratio | Total discharged divided by total transferred in (below 1 means discharges are not keeping up) |

| | 2023 | 2024 | 2025 | Whole period |
|---|---|---|---|---|
| Children under care (last report) | 11,337 | 6,610 | 2,502 | 2,502 |
| Net intake pressure (per reported day) | -131.0 | +3.4 | -12.4 | -44.7 |
| Volatility index (%) | 2.92 | 2.23 | 2.33 | 2.48 |
| Backlog accumulation rate (per calendar day) | -85.8 | +2.4 | -8.3 | -30.0 |
| Discharge offset ratio | 1.83 | 0.98 | 1.75 | 1.35 |

## How it works

```
Raw CSV (never edited)
  -> rename columns -> drop 450 empty rows -> fix types ("2,484" -> 2484)
  -> sort oldest first, check duplicates -> complete 1,075-day calendar (is_reported flag)
  -> validation flags (anomaly report) -> derived metrics -> KPIs
  -> Streamlit dashboard, research paper figures
```

Key design decisions:

- **Unreported days are never filled.** Only 720 of 1,075 calendar days have a report (306 of the missing days are Fridays or Saturdays). A missing snapshot and a missing flow are different problems, so averages are per *reported* day, and windows are measured in calendar days.
- **Anomalies are flagged, not deleted.** 106 flags on 104 dates are saved in `data/processed/anomaly_report.csv` (for example, 86 reports where transfers exceed custody).
- **Strain and relief are relative.** They mean the top and bottom quarter of the 14-day average (above 8,282 or below 2,494 children for at least 7 consecutive reports). No official capacity figure exists in the data.
- **Every metric has a hand-checked test.**

## Project structure

```
uac-care-analytics/
├── app/
│   ├── app.py                 # Streamlit dashboard
│   └── style.py               # page CSS and layout helpers (per theme)
├── data/
│   ├── raw/                   # original CSV (never modified)
│   └── processed/             # uac_daily_clean.csv, anomaly_report.csv
├── docs/images/               # screenshots used in this README
├── notebooks/                 # 01 to 12: loading, validation, metrics, trends, KPIs
├── reports/
│   ├── UAC_Care_Analytics_Research_Paper.pdf
│   ├── UAC_Care_Analytics_Executive_Summary.pdf
│   ├── make_figures.py        # rebuilds every figure in the paper
│   └── figures/
├── src/
│   ├── cleaning.py            # raw CSV -> validated daily table
│   ├── metrics.py             # load, net intake, growth, backlog, rolling, strain/relief
│   ├── trends.py              # daily, weekly, monthly summaries
│   ├── compare.py             # period comparisons
│   ├── kpis.py                # the five KPIs for any date range
│   ├── forecast.py            # exploratory forecasts and rolling-origin backtest
│   ├── charts.py              # Plotly charts (pure functions)
│   ├── themes.py              # the three colour themes
│   └── pipeline.py            # builds the full analysis table in one call
├── tests/                     # 81 automated tests
├── .streamlit/config.toml     # base theme
├── requirements.txt           # what the app needs
└── requirements-dev.txt       # notebooks, tests, figures
```

## Quick start

```bash
git clone https://github.com/Preetham-18/uac-care-analytics.git
cd uac-care-analytics

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt

python -m src.cleaning            # builds data/processed/uac_daily_clean.csv
streamlit run app/app.py          # opens the dashboard at http://localhost:8501
```

Run the dashboard from the project root so the theme file `.streamlit/config.toml` is found.

## Data

The dataset (`HHS_Unaccompanied_Alien_Children_Program.csv`) holds daily reporting from 12 Jan 2023 to 21 Dec 2025 and was supplied with the internship project brief.

| Column | Meaning |
|---|---|
| Date | Reporting date |
| Children apprehended and placed in CBP custody | Daily intake (flow) |
| Children in CBP custody | Active CBP load (stock) |
| Children transferred out of CBP custody | Movement into HHS (flow) |
| Children in HHS Care | Active HHS load (stock) |
| Children discharged from HHS Care | Sponsor placements (flow) |

Place the raw file in `data/raw/` before running `python -m src.cleaning`. The data was used as supplied and was not independently verified against official publications.

## Tests

```bash
python -m pytest -q tests
```

The suite covers cleaning, each metric (with hand-calculated examples such as 500 + 4,000 = 4,500), edge cases (empty ranges, division by zero, unreported days), KPIs, charts, themes, and forecasting, including a check that forecasts never use future data.

## Limitations

- Strain and relief are relative to 2023 to 2025, not to an official capacity.
- Flows on unreported days are unknown, and in 2023 the reported flows do not reconcile with the headcount.
- Three years contain few regime changes, so thresholds and forecasts generalise only weakly.
- The data has no facility, age, nationality or policy information, so the analysis describes what happened and cannot say why.

## Tech stack

Python, pandas, NumPy, Plotly, Streamlit, Matplotlib (paper figures), pytest, Jupyter, Git and GitHub.

<details>
<summary><b>20-day build log</b></summary>

| Day | What was built |
|---|---|
| 1 | Repository, folder structure, virtual environment |
| 2 | Loaded and inspected the data, renamed columns |
| 3 | Real dates, sorting, complete 1,075-day calendar, gap analysis |
| 4 | Validation rules and anomaly report |
| 5 | Reusable cleaning pipeline and processed dataset |
| 6 | Total system load and net daily intake |
| 7 | Growth rate and cumulative net intake, flow reconciliation |
| 8 | Backlog indicators (two definitions) |
| 9 | Daily, weekly and monthly trends |
| 10 | Rolling averages and the Care Load Volatility Index |
| 11 | Strain and relief window detection |
| 12 | Early vs late comparison, CBP vs HHS |
| 13 | The five KPIs |
| 14 to 16 | Streamlit dashboard: date range, KPI cards, charts, quick select, time view, backlog tab |
| 17 | Story-first redesign: annotated chart, two-tanks diagram, calendar heatmap |
| After | Three switchable themes, exploratory forecasting backtest, research paper, executive summary |

</details>

## Author

**Preetham K P**, Data Analytics Intern, Unified Mentor Pvt. Ltd.

## License

Released under the [MIT License](LICENSE).
