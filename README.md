# Irish Healthcare Demand Analytics and Hospital Resource Planning

Public-data analytics for Irish hospital waiting lists and annual hospital activity.  
Forecasting uses the **NTPF monthly outpatient national waiting-list stock**. Annual discharges and bed-days from JQ12, KTA30, and HIPE stay in the descriptive analysis.

## Usefulness and contribution

Irish hospital demand is published as separate official series that answer different questions. NTPF waiting lists are a **monthly stock** of people still waiting. JQ12, KTA30, and HIPE discharges and bed-days are **annual activity**. Putting those series on one chart, or training a forecast on the annual files, treats a snapshot and a yearly flow as the same measurement. This repository is a reproducible data-science study of which public series can support a forecast, how that forecast should be tested, and what the annual activity series can still explain beside it.

### What the study contributes

- **A defined forecasting target.** The only modelled series is the national outpatient waiting-list total for adults and children together, at monthly frequency. Inpatient and day-case waiting lists are explored descriptively. Annual activity is kept out of the training data because no public monthly discharge or bed-day series matches that design.
- **A chronological experiment, not a random split.** Training ends in December 2024 (45 months), validation covers 2025 (12 months), and the test window is the months after validation through the latest archive (10 months in the recorded run). Future months never enter training. That is the evaluation a planning series actually has to survive.
- **A baseline-first model comparison.** Every run fits a seasonal naive forecast, a moving average, ETS, and SARIMA. Random forest is included when the training window is long enough. On the recorded run the validation leader is the seasonal naive model (MAE about 19,355; MAPE 3.13%). The test leader is ETS (MAE about 3,772; MAPE 0.57%). Publishing both rankings is the result: a more flexible model is not automatically the one that should be trusted, and a short test window can favour a different method from the validation window.
- **Cleaning that is part of the method.** Archive dates are parsed day-first. Thousands separators are removed before numeric conversion. Hospital-level and specialty-level files are not added together. An Adult+Child national series is built by summing those groups. The single missing outpatient month (June 2021) is left missing in the published series and is interpolated, with a one-month limit, only inside the forecast module.
- **Quality and provenance as outputs, not as an afterword.** Each download keeps its URL, retrieval time, byte size, and SHA-256. The quality report counts months, names the gap, and records row counts and year spans for the annual tables. A later analyst can see whether a changed forecast came from a changed file or from a changed model.
- **A boundary for decision support.** The waiting list counts people still waiting. It does not count treatments, removals, or referrals. A lower stock can come from more treatment, fewer referrals, reclassification, or disclosure control. JQ12 carries a series break from 2020, when private acute hospitals entered the activity figures. Those limits are why the dashboard separates the forecast page from the annual activity page.

### What a reader can use it for

A health-service analyst can see how large the outpatient stock is, how much of it sits beyond 18 months, and whether that mix is shifting. A forecasting reviewer can compare five models on the same chronological cuts and see the residual pattern, rather than a single accuracy number. A data engineer can rerun the ingest, check the hashes, and load the same grain into PostgreSQL views. The contribution is the joined-up, auditable analysis of public Irish hospital demand, with the forecast restricted to the series whose frequency and definition can support it.

The recorded numbers behind these claims are in the next section and in `reports/forecast_summary.json`, `reports/forecast_metrics.csv`, and `reports/data_quality_report.json`.

## What this repository contains

- Ingestion of official open data (NTPF CSVs, DoH JQ12, CSO PxStat KTA30 / HIPE03 / HIPE06)
- Cleaning with documented decisions (`docs/cleaning_decisions.md`)
- PostgreSQL schema, views (CTEs / window functions), and diagnostic SQL
- Chronological forecasting: seasonal naive, moving average, ETS, SARIMA, and Random Forest when training length allows
- Streamlit app with five pages
- pytest suite, Ruff config, and GitHub Actions CI

## Results from the recorded pipeline run (2026-12-05 UTC)

Numbers below come from `reports/forecast_summary.json`, `reports/forecast_metrics.csv`, and `reports/data_quality_report.json` after executing `python -m src.pipeline` on this machine.

### Waiting-list series (OP national, Adult+Child)

| Item | Value |
| --- | --- |
| Month span | 2021-04 to 2026-10 |
| Distinct months with data | 66 |
| Missing month in span | 2021-06 (1) |
| Latest total waiting | 699,992 (archive month 2026-10) |

### Chronological splits

| Split | End month | n |
| --- | --- | --- |
| Train | 2024-12 | 45 |
| Validation | 2025-12 | 12 |
| Test | after validation through latest | 10 |

### Forecast metrics (MAE / RMSE / MAPE)

**Validation (best by MAE = seasonal_naive)**

| Model | MAE | RMSE | MAPE (%) |
| --- | ---: | ---: | ---: |
| seasonal_naive | 19355.3 | 27166.3 | 3.13 |
| sarima | 22685.2 | 31410.6 | 3.67 |
| random_forest | 25182.0 | 31942.7 | 4.08 |
| ets | 31622.7 | 38038.2 | 5.15 |
| moving_average | 34855.3 | 40344.2 | 5.68 |

**Test (best by MAE = ets)**

| Model | MAE | RMSE | MAPE (%) |
| --- | ---: | ---: | ---: |
| ets | 3772.5 | 4023.4 | 0.57 |
| sarima | 13726.6 | 19232.6 | 2.00 |
| moving_average | 50526.2 | 55092.3 | 7.45 |
| seasonal_naive | 70217.7 | 70449.1 | 10.50 |
| random_forest | 81584.3 | 83565.8 | 12.13 |

SARIMA emitted statsmodels convergence warnings on this run; residuals and metrics are still reported. Random Forest underperformed both splits relative to the best classical models.

### Activity tables (descriptive)

| Table | Rows loaded | Years |
| --- | ---: | --- |
| JQ12 | 140 | 2015–2024 |
| KTA30 | 154 | 2014–2024 |
| HIPE03 | 30 | 2015–2024 |
| HIPE06 | 30 | 2015–2024 |

PostgreSQL load from the same run: **6,900** waiting-list fact rows and **354** annual activity fact rows.

## Architecture

```text
healthcare-demand-analytics/
├── app/                 # Streamlit (Home + 4 pages)
├── configs/             # sources.yaml, forecast.yaml
├── data/raw/            # downloads (gitignored)
├── data/processed/      # parquet + small CSV samples
├── docs/                # cleaning + provenance
├── notebooks/
├── reports/             # metrics, quality, figures, logs
├── sql/ddl|views|analysis
├── src/ingestion|cleaning|analysis|forecasting|visualization
└── tests/
```

## Requirements

- Python 3.10+
- PostgreSQL 14+ (local)
- Windows or Linux

## Setup (Linux / macOS / Git Bash)

```bash
git clone <your-fork-or-remote-url> healthcare-demand-analytics
cd healthcare-demand-analytics
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
# .\.venv\Scripts\Activate.ps1
# Windows cmd:
# .\.venv\Scripts\activate.bat

pip install -r requirements.txt
cp .env.example .env
```

### PostgreSQL

Create a role and database matching `.env.example` (or edit `DATABASE_URL`):

```bash
# Linux example
sudo -u postgres createuser -s healthcare || true
sudo -u postgres psql -c "ALTER USER healthcare WITH PASSWORD 'healthcare';"
sudo -u postgres createdb -O healthcare healthcare_demand || true
```

Windows: create the same user/database in pgAdmin or `psql`, then set `DATABASE_URL` in `.env`.

## Run the pipeline

```bash
export PYTHONPATH=.
# Windows PowerShell: $env:PYTHONPATH="."
python -m src.pipeline
```

This downloads public files, cleans them, fits forecasts, loads PostgreSQL, writes figures, and regenerates quality reports.

## Streamlit

```bash
export PYTHONPATH=.
streamlit run app/Home.py
```

Pages: Executive Overview (Home), Hospital Activity, Waiting List Analytics, Predictive Analytics, Data Quality. The browser tab uses `app/assets/favicon.png`.

## Tests and lint

```bash
export PYTHONPATH=.
ruff check src tests app
pytest -q
```

To skip the live Postgres connectivity test: `SKIP_DB_TESTS=1 pytest -q`.

## SQL

DDL and views are applied automatically during `src.load_db`. Manual examples:

```bash
psql "$DATABASE_URL_WITHOUT_DRIVER" -f sql/analysis/020_activity_diagnostics.sql
```

Useful views: `v_op_national_monthly`, `v_op_hospital_latest`, `v_forecast_leaderboard`.

## Data licences

- NTPF: PSI re-use (S.I. 279 of 2005) — acknowledge source; see https://www.ntpf.ie/information-re-use/
- JQ12 / KTA30 / HIPE open data: Creative Commons Attribution 4.0

Do not commit large raw downloads. Sidecar `.meta.json` files under `data/raw/` record URL, timestamp, and SHA-256 for each download.

## Limitations

- No public monthly discharge or bed-day series suitable for the same forecasting design; annual activity remains descriptive.
- NTPF publishes waiting **stocks**, not treatments/removals.
- Statistical disclosure control aggregates small cells.
- One missing OP month (2021-06) in the Open Data window; modelling uses limited time interpolation (`limit=1`) only inside the forecast module.
- Model rankings differ between validation and test; short test windows can favour trend models that happen to match the holdout regime.

## Project status

Local analytics repository. Create the empty GitHub remote yourself, then push (see release notes / coordinator instructions for exact Git Bash commands).
