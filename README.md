# Irish Healthcare Demand Analytics and Hospital Resource Planning

Public-data analytics for Irish hospital waiting lists and annual hospital activity.  
Forecasting is limited to **NTPF monthly outpatient national waiting-list totals**. Annual discharges and bed-days from JQ12 / KTA30 / HIPE are descriptive and diagnostic only.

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

Pages: Executive Overview (Home), Hospital Activity, Waiting List Analytics, Predictive Analytics, Data Quality.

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
