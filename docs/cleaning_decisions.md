# Cleaning decisions

All decisions below were applied in code under `src/cleaning/` and exercised in a real pipeline run.

## NTPF Open Data waiting lists

1. **Date parsing** — `ArchiveDate` is parsed day-first (`DD/MM/YYYY`).
2. **Numeric parsing** — Thousands separators (e.g. `1,001`) are stripped before casting to float.
3. **Schema scope** — Only modern Open Data columns (`ArchiveDate`, `Adult_Child`, hospital or specialty name, waiting bands, `Total`) are ingested for forecasting. Legacy long-format files are not mixed into the national forecast series.
4. **National totals** — Sum of hospital rows within a care type and adult/child category. Hospital-grain and specialty-grain files are never added together.
5. **Adult + Child** — A synthetic `adult_child='All'` national series is created by summing Adult and Child hospital rows for the same archive date.
6. **Duplicates** — If the same hospital/adult_child/care_type/archive_date appears more than once across year files, the last row after sort order is kept.
7. **Missing months** — Months absent inside the observed span (e.g. June 2021 for OP) are recorded in `ntpf_*_month_gaps.csv`. They are **not** filled in the published sample CSV.
8. **Forecast interpolation** — For modelling only, the national OP series is time-interpolated with `limit=1` so a single-month gap does not break seasonal models. This is an explicit modelling choice, not an official NTPF value.
9. **SDC** — Rows labelled or aggregated as small volume by NTPF are left as published; no invented cell values.

## JQ12 / KTA30 / HIPE annual activity

1. BOM / quoted column names from CSO/DoH CSVs are normalised.
2. `VALUE` / `Year` are coerced to numeric; non-year rows are dropped.
3. JQ12 flag `B` is mapped to `break_flag=True` (series break from 2020 private acute hospital inclusion).
4. These tables are loaded for **descriptive/diagnostic** use only and are excluded from the forecasting module.

## General

1. Raw downloads stay under `data/raw/` (gitignored) with sidecar `.meta.json` (URL, UTC timestamp, SHA-256, byte size).
2. Small processed samples under `data/processed/samples/` may be committed for reproducibility checks.
