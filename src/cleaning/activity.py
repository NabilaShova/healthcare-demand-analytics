"""Clean annual hospital activity tables (JQ12, KTA30, HIPE) — descriptive use only."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from src.paths import DATA_PROCESSED_DIR, DATA_RAW_DIR, ensure_dirs

logger = logging.getLogger(__name__)


def _latest_raw_dir(source: str) -> Path:
    base = DATA_RAW_DIR / source
    stamped = sorted([p for p in base.iterdir() if p.is_dir()], reverse=True)
    if not stamped:
        raise FileNotFoundError(f"No raw downloads under {base}")
    return stamped[0]


def clean_jq12() -> pd.DataFrame:
    raw_dir = _latest_raw_dir("jq12")
    path = next(raw_dir.glob("*.csv"))
    df = pd.read_csv(path, encoding="utf-8-sig")
    # Normalise BOM-ish first column name
    df.columns = [c.lstrip("\ufeff").strip().strip('"') for c in df.columns]
    rename = {
        "STATISTIC": "statistic",
        "Statistic Label": "statistic_label",
        "YEAR": "year_code",
        "Year": "year",
        "CARETYPE": "care_type",
        "Type of Care": "care_type_label",
        "MEASURE": "measure",
        "Measure": "measure_label",
        "UNIT": "unit",
        "VALUE": "value",
        "FLAG": "flag",
        "Flag": "flag_label",
    }
    df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["source_table"] = "JQ12"
    df["frequency"] = "annual"
    df["break_flag"] = df.get("flag", pd.Series([None] * len(df))).fillna("").eq("B")
    # Decision: retain rows with null VALUE (none expected) but drop non-year headers if any
    df = df[df["year"].notna()].copy()
    return df


def _read_cso_csv(code: str) -> pd.DataFrame:
    raw_dir = _latest_raw_dir("cso")
    path = raw_dir / f"{code}.csv"
    df = pd.read_csv(path, encoding="utf-8-sig")
    df.columns = [c.lstrip("\ufeff").strip().strip('"') for c in df.columns]
    return df


def clean_kta30() -> pd.DataFrame:
    df = _read_cso_csv("KTA30")
    # Expected columns include Statistic Label, Year, VALUE
    colmap = {}
    for c in df.columns:
        cl = c.lower()
        if "statistic label" in cl:
            colmap[c] = "measure_label"
        elif c in {"STATISTIC", "Statistic"} or cl == "statistic":
            colmap[c] = "measure_code"
        elif c == "Year" or cl == "year":
            colmap[c] = "year"
        elif c == "VALUE" or cl == "value":
            colmap[c] = "value"
        elif c == "UNIT" or cl == "unit":
            colmap[c] = "unit"
    out = df.rename(columns=colmap)
    out["year"] = pd.to_numeric(out["year"], errors="coerce").astype("Int64")
    out["value"] = pd.to_numeric(out["value"], errors="coerce")
    out["source_table"] = "KTA30"
    out["frequency"] = "annual"
    out["break_flag"] = False
    return out[out["year"].notna()].copy()


def clean_hipe(code: str) -> pd.DataFrame:
    df = _read_cso_csv(code)
    colmap = {}
    for c in df.columns:
        cl = c.lower()
        if "statistic label" in cl or c == "STATISTIC Label":
            colmap[c] = "measure_label"
        elif c.startswith("STATISTIC") and "label" not in cl:
            colmap[c] = "measure_code"
        elif c == "Year" or cl == "year":
            colmap[c] = "year"
        elif c == "VALUE" or cl == "value":
            colmap[c] = "value"
        elif c == "UNIT" or cl == "unit":
            colmap[c] = "unit"
        elif "inpatient" in cl or "daycase" in cl or c in {"C04054V04616"}:
            # Keep descriptive label column if present
            if "label" not in colmap.values():
                # Prefer human label columns
                pass
        elif c in {"Inpatient/ Daycase", "Inpatient"}:
            colmap[c] = "segment"
    out = df.rename(columns=colmap)
    if "segment" not in out.columns:
        # try common label column names
        for c in df.columns:
            if c in {"Inpatient/ Daycase", "Inpatient"}:
                out["segment"] = df[c]
                break
        else:
            out["segment"] = "All"
    out["year"] = pd.to_numeric(out["year"], errors="coerce").astype("Int64")
    out["value"] = pd.to_numeric(out["value"], errors="coerce")
    out["source_table"] = code
    out["frequency"] = "annual"
    out["break_flag"] = False
    return out[out["year"].notna()].copy()


def process_activity() -> dict[str, Path]:
    ensure_dirs()
    written: dict[str, Path] = {}

    jq = clean_jq12()
    jq_path = DATA_PROCESSED_DIR / "jq12_hospital_activities.parquet"
    jq.to_parquet(jq_path, index=False)
    jq.to_csv(DATA_PROCESSED_DIR / "samples" / "jq12_hospital_activities.csv", index=False)
    written["jq12"] = jq_path

    kta = clean_kta30()
    kta_path = DATA_PROCESSED_DIR / "kta30_summary.parquet"
    kta.to_parquet(kta_path, index=False)
    kta.to_csv(DATA_PROCESSED_DIR / "samples" / "kta30_summary.csv", index=False)
    written["kta30"] = kta_path

    for code in ("HIPE03", "HIPE06"):
        try:
            h = clean_hipe(code)
        except FileNotFoundError:
            logger.warning("Missing %s", code)
            continue
        path = DATA_PROCESSED_DIR / f"{code.lower()}_activity.parquet"
        h.to_parquet(path, index=False)
        h.to_csv(DATA_PROCESSED_DIR / "samples" / f"{code.lower()}_activity.csv", index=False)
        written[code.lower()] = path
        logger.info("%s rows=%d years=%s", code, len(h), sorted(h["year"].dropna().unique().tolist()))

    logger.info("JQ12 rows=%d; KTA30 rows=%d", len(jq), len(kta))
    return written
