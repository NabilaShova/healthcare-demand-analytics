"""Data quality and provenance report generation from real processed outputs."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.paths import DATA_PROCESSED_DIR, LOGS_DIR, REPORTS_DIR, ensure_dirs

logger = logging.getLogger(__name__)


def _latest_manifest() -> Path | None:
    files = sorted(LOGS_DIR.glob("ingest_manifest_*.json"), reverse=True)
    return files[0] if files else None


def build_quality_report() -> Path:
    ensure_dirs()
    report: dict = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "sources": [],
        "waiting_list": {},
        "activity": {},
        "issues": [],
    }

    manifest = _latest_manifest()
    if manifest:
        records = json.loads(manifest.read_text(encoding="utf-8"))
        report["ingest_manifest"] = str(manifest)
        for rec in records:
            report["sources"].append(
                {
                    "source": rec.get("source"),
                    "url": rec.get("url"),
                    "sha256": rec.get("sha256"),
                    "bytes": rec.get("bytes"),
                    "retrieved_at_utc": rec.get("retrieved_at_utc"),
                    "licence": rec.get("licence"),
                    "attribution": rec.get("attribution"),
                    "table_code": rec.get("table_code"),
                    "care_type": rec.get("care_type"),
                    "year": rec.get("year"),
                }
            )
    else:
        report["issues"].append("No ingest manifest found")

    op_path = DATA_PROCESSED_DIR / "ntpf_op_national.parquet"
    if op_path.exists():
        op = pd.read_parquet(op_path)
        all_rows = op[op["adult_child"] == "All"].copy()
        all_rows["month"] = pd.to_datetime(all_rows["archive_date"]).dt.to_period("M")
        months = sorted(all_rows["month"].unique())
        gaps_path = DATA_PROCESSED_DIR / "ntpf_op_month_gaps.csv"
        missing = 0
        missing_months = []
        if gaps_path.exists():
            gaps = pd.read_csv(gaps_path, parse_dates=["month"])
            missing_months = gaps.loc[gaps["is_missing"], "month"].dt.strftime("%Y-%m").tolist()
            missing = len(missing_months)
        report["waiting_list"] = {
            "care_type": "OP",
            "grain": "national",
            "adult_child": "All",
            "n_rows_national_all": int(len(all_rows)),
            "n_distinct_months": int(len(months)),
            "month_start": str(months[0]) if months else None,
            "month_end": str(months[-1]) if months else None,
            "missing_months_in_span": missing_months,
            "n_missing_months_in_span": missing,
            "latest_total_waiting": float(all_rows.sort_values("archive_date").iloc[-1]["total_waiting"]),
            "min_total_waiting": float(all_rows["total_waiting"].min()),
            "max_total_waiting": float(all_rows["total_waiting"].max()),
        }
        if missing:
            report["issues"].append(
                f"OP national series has {missing} missing month(s) in span: {missing_months}"
            )
    else:
        report["issues"].append("Missing ntpf_op_national.parquet")

    jq_path = DATA_PROCESSED_DIR / "jq12_hospital_activities.parquet"
    if jq_path.exists():
        jq = pd.read_parquet(jq_path)
        discharges = jq[jq["measure"] == "DISCHARGES"]
        report["activity"]["jq12"] = {
            "rows": int(len(jq)),
            "years": sorted(int(y) for y in jq["year"].dropna().unique()),
            "n_break_flag_rows": int(jq["break_flag"].sum()),
            "inpatient_discharges_years": sorted(int(y) for y in discharges["year"].dropna().unique()),
        }

    for code in ("kta30", "hipe03", "hipe06"):
        path = DATA_PROCESSED_DIR / (
            "kta30_summary.parquet" if code == "kta30" else f"{code}_activity.parquet"
        )
        if path.exists():
            df = pd.read_parquet(path)
            report["activity"][code] = {
                "rows": int(len(df)),
                "years": sorted(int(y) for y in df["year"].dropna().unique()),
            }

    # Forecast metrics presence
    metrics = REPORTS_DIR / "forecast_metrics.csv"
    if metrics.exists():
        m = pd.read_csv(metrics)
        report["forecast"] = {
            "metrics_file": str(metrics),
            "rows": int(len(m)),
            "models": sorted(m["model"].unique().tolist()),
            "splits": sorted(m["split"].unique().tolist()),
        }
    else:
        report["issues"].append("forecast_metrics.csv not generated yet")

    out = REPORTS_DIR / "data_quality_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Human-readable markdown
    md = REPORTS_DIR / "data_quality_report.md"
    lines = [
        "# Data quality report",
        "",
        f"Generated (UTC): `{report['generated_at_utc']}`",
        "",
        "## Ingested sources",
        "",
    ]
    for s in report["sources"]:
        lines.append(
            f"- **{s.get('source')}** `{s.get('table_code') or s.get('care_type') or ''}`"
            f" bytes={s.get('bytes')} sha256=`{s.get('sha256')}`"
        )
        lines.append(f"  - URL: {s.get('url')}")
        lines.append(f"  - Licence: {s.get('licence')}")
    lines.extend(["", "## Waiting list (OP national, Adult+Child)", ""])
    for k, v in report.get("waiting_list", {}).items():
        lines.append(f"- **{k}**: {v}")
    lines.extend(["", "## Activity tables", ""])
    for k, v in report.get("activity", {}).items():
        lines.append(f"- **{k}**: {v}")
    lines.extend(["", "## Issues", ""])
    if report["issues"]:
        lines.extend([f"- {i}" for i in report["issues"]])
    else:
        lines.append("- None recorded")
    if "forecast" in report:
        lines.extend(["", "## Forecast artefacts", "", f"- {report['forecast']}"])
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info("Wrote %s and %s", out, md)
    return out
