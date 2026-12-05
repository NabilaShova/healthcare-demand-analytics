"""Load processed parquet/CSV tables into PostgreSQL."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

import pandas as pd
from sqlalchemy import text

from src.db import apply_ddl, get_engine
from src.paths import DATA_PROCESSED_DIR, REPORTS_DIR, ensure_dirs

logger = logging.getLogger(__name__)


def seed_sources(conn) -> None:
    rows = [
        (
            "ntpf",
            "National Treatment Purchase Fund",
            "https://www.ntpf.ie/waiting-list-data/open-data/",
            "Re-use of Public Sector Information Regulations 2005 (S.I. 279 of 2005)",
            "National Treatment Purchase Fund (NTPF)",
            "Monthly waiting-list open data CSVs",
        ),
        (
            "jq12",
            "Department of Health",
            "https://data.gov.ie/dataset/jq12-hospital-activities",
            "Creative Commons Attribution 4.0",
            "Department of Health (Ireland)",
            "Annual hospital activities (Joint Questionnaire)",
        ),
        (
            "kta30",
            "Department of Health",
            "https://data.gov.ie/dataset/kta30-public-acute-hospital-summary-statistics",
            "Creative Commons Attribution 4.0",
            "Department of Health (Ireland)",
            "Key Trends public acute hospital summary",
        ),
        (
            "hipe03",
            "Health Service Executive",
            "https://data.gov.ie/dataset/hipe03-hospital-discharges",
            "Creative Commons Attribution 4.0",
            "Health Service Executive",
            "HIPE discharges inpatient/daycase",
        ),
        (
            "hipe06",
            "Health Service Executive",
            "https://data.gov.ie/dataset/hipe06-number-of-bed-days",
            "Creative Commons Attribution 4.0",
            "Health Service Executive",
            "HIPE bed days",
        ),
    ]
    for row in rows:
        conn.execute(
            text(
                """
                INSERT INTO dim_source (source_id, publisher, landing_page, licence, attribution, notes)
                VALUES (:a, :b, :c, :d, :e, :f)
                ON CONFLICT (source_id) DO UPDATE SET
                    publisher = EXCLUDED.publisher,
                    landing_page = EXCLUDED.landing_page,
                    licence = EXCLUDED.licence,
                    attribution = EXCLUDED.attribution,
                    notes = EXCLUDED.notes
                """
            ),
            {"a": row[0], "b": row[1], "c": row[2], "d": row[3], "e": row[4], "f": row[5]},
        )


def load_waiting(conn) -> int:
    conn.execute(text("TRUNCATE fact_waiting_list_monthly RESTART IDENTITY"))
    total = 0
    for care in ("OP", "IPDC"):
        n_path = DATA_PROCESSED_DIR / f"ntpf_{care.lower()}_national.parquet"
        h_path = DATA_PROCESSED_DIR / f"ntpf_{care.lower()}_hospital.parquet"
        frames = []
        if n_path.exists():
            frames.append(pd.read_parquet(n_path))
        if h_path.exists():
            frames.append(pd.read_parquet(h_path))
        if not frames:
            continue
        df = pd.concat(frames, ignore_index=True)
        df["month_start"] = pd.to_datetime(df["archive_date"]).dt.to_period("M").dt.to_timestamp()
        if "specialty_name" not in df.columns:
            df["specialty_name"] = None
        if "hospital_name" not in df.columns:
            df["hospital_name"] = None
        if "source_file" not in df.columns:
            df["source_file"] = None
        keep = [
            "archive_date",
            "month_start",
            "care_type",
            "adult_child",
            "grain",
            "hospital_name",
            "specialty_name",
            "waiting_0_6",
            "waiting_6_12",
            "waiting_12_18",
            "waiting_18_plus",
            "total_waiting",
            "schema_version",
            "source_file",
        ]
        for col in keep:
            if col not in df.columns:
                df[col] = None
        out = df[keep].copy()
        out.to_sql("fact_waiting_list_monthly", conn, if_exists="append", index=False, method="multi", chunksize=1000)
        total += len(out)
    return total


def load_activity(conn) -> int:
    conn.execute(text("TRUNCATE fact_hospital_activity_annual RESTART IDENTITY"))
    rows = 0

    jq = pd.read_parquet(DATA_PROCESSED_DIR / "jq12_hospital_activities.parquet")
    jq_out = pd.DataFrame(
        {
            "year": jq["year"],
            "source_table": "JQ12",
            "measure_code": jq["measure"],
            "measure_label": jq["measure_label"],
            "segment": jq["care_type_label"],
            "unit": jq["unit"],
            "value": jq["value"],
            "break_flag": jq["break_flag"],
        }
    )
    jq_out.to_sql("fact_hospital_activity_annual", conn, if_exists="append", index=False, method="multi")
    rows += len(jq_out)

    kta = pd.read_parquet(DATA_PROCESSED_DIR / "kta30_summary.parquet")
    kta_out = pd.DataFrame(
        {
            "year": kta["year"],
            "source_table": "KTA30",
            "measure_code": kta.get("measure_code"),
            "measure_label": kta["measure_label"],
            "segment": "Ireland",
            "unit": kta.get("unit"),
            "value": kta["value"],
            "break_flag": False,
        }
    )
    kta_out.to_sql("fact_hospital_activity_annual", conn, if_exists="append", index=False, method="multi")
    rows += len(kta_out)

    for code in ("HIPE03", "HIPE06"):
        path = DATA_PROCESSED_DIR / f"{code.lower()}_activity.parquet"
        if not path.exists():
            continue
        h = pd.read_parquet(path)
        h_out = pd.DataFrame(
            {
                "year": h["year"],
                "source_table": code,
                "measure_code": h.get("measure_code"),
                "measure_label": h["measure_label"],
                "segment": h.get("segment", "All"),
                "unit": h.get("unit"),
                "value": h["value"],
                "break_flag": False,
            }
        )
        h_out.to_sql("fact_hospital_activity_annual", conn, if_exists="append", index=False, method="multi")
        rows += len(h_out)
    return rows


def load_forecasts(conn) -> None:
    conn.execute(text("TRUNCATE fact_forecast RESTART IDENTITY"))
    conn.execute(text("TRUNCATE fact_model_metrics RESTART IDENTITY"))
    metrics = REPORTS_DIR / "forecast_metrics.csv"
    preds = REPORTS_DIR / "forecast_predictions.csv"
    if metrics.exists():
        m = pd.read_csv(metrics)
        out = pd.DataFrame(
            {
                "model_name": m["model"],
                "split_role": m["split"],
                "mae": m["mae"],
                "rmse": m["rmse"],
                "mape": m["mape"],
                "n_obs": m["n"],
            }
        )
        out.to_sql("fact_model_metrics", conn, if_exists="append", index=False, method="multi")
    if preds.exists():
        p = pd.read_csv(preds, parse_dates=["month"])
        out = pd.DataFrame(
            {
                "model_name": p["model"],
                "split_role": p["split"],
                "month_start": p["month"].dt.date,
                "y_true": p["y_true"],
                "y_pred": p["y_pred"],
                "residual": p["residual"],
            }
        )
        out.to_sql("fact_forecast", conn, if_exists="append", index=False, method="multi")


def load_all() -> dict[str, int]:
    ensure_dirs()
    engine = get_engine()
    apply_ddl(engine)
    with engine.begin() as conn:
        seed_sources(conn)
        run = conn.execute(
            text("INSERT INTO ingest_run (started_at, notes) VALUES (:t, :n) RETURNING run_id"),
            {"t": datetime.now(timezone.utc), "n": "full load"},
        ).scalar_one()
        waiting_rows = load_waiting(conn)
        activity_rows = load_activity(conn)
        load_forecasts(conn)
        conn.execute(
            text("UPDATE ingest_run SET finished_at = :t WHERE run_id = :id"),
            {"t": datetime.now(timezone.utc), "id": run},
        )
    logger.info("Loaded waiting_rows=%d activity_rows=%d run_id=%s", waiting_rows, activity_rows, run)
    return {"waiting_rows": waiting_rows, "activity_rows": activity_rows, "run_id": int(run)}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    print(load_all())
