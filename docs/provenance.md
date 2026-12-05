# Provenance

This project uses **public open data only**. No synthetic official statistics are invented.

## Sources

| Source ID | Publisher | Landing page | Licence |
| --- | --- | --- | --- |
| ntpf | National Treatment Purchase Fund | https://www.ntpf.ie/waiting-list-data/open-data/ | Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005) — https://www.ntpf.ie/information-re-use/ |
| jq12 | Department of Health | https://data.gov.ie/dataset/jq12-hospital-activities | CC BY 4.0 |
| kta30 | Department of Health | https://data.gov.ie/dataset/kta30-public-acute-hospital-summary-statistics | CC BY 4.0 |
| hipe03 | Health Service Executive (via CSO PxStat) | https://data.gov.ie/dataset/hipe03-hospital-discharges | CC BY 4.0 |
| hipe06 | Health Service Executive (via CSO PxStat) | https://data.gov.ie/dataset/hipe06-number-of-bed-days | CC BY 4.0 |

Exact download URLs are listed in `configs/sources.yaml`. Each download writes a `.meta.json` sidecar with `url`, `retrieved_at_utc`, `sha256`, and `bytes`.

## Attribution requirements

- **NTPF:** Acknowledge the source and copyright when redistributing; reproduce accurately; do not mislead; do not use principally to advertise a product/service.
- **CC BY 4.0 datasets:** Provide attribution to the publisher and a link to the licence.

## What is not used as a forecasting target

- JQ12 discharges / bed days / occupancy (annual)
- KTA30 / HIPE annual activity
- HSE www2 dashboards (not machine-ingestible source of record)

## Pipeline artefacts that record provenance

- `reports/logs/ingest_manifest_*.json`
- `reports/data_quality_report.json` / `.md`
- PostgreSQL `dim_source`, `ingest_run`, `ingest_file`
