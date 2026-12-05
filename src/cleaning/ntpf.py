"""Clean and aggregate NTPF Open Data waiting-list CSVs.

Cleaning decisions (documented here and in reports/cleaning_decisions.md):
1. Parse ArchiveDate as day-first European dates (DD/MM/YYYY).
2. Strip thousands separators from numeric band/total columns.
3. Restrict to Open Data modern schema (ArchiveDate, Adult_Child, HospitalName|Speciality).
4. National totals are sums across hospitals for a care type; do not mix hospital and
   specialty grains in the same total (would double-count conceptually).
5. Preserve Adult/Child rows; also emit Adult+Child national totals as adult_child='All'.
6. Mark months present in the expected Open Data window but missing as gap rows
   (not imputed in the official series; forecast module may optionally interpolate).
7. Numbers under SDC 'Small Volume' hospital names are kept as published; no invented fills.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from src.paths import DATA_PROCESSED_DIR, DATA_RAW_DIR, ensure_dirs

logger = logging.getLogger(__name__)

BAND_COLS = ["waiting_0_6", "waiting_6_12", "waiting_12_18", "waiting_18_plus", "total_waiting"]


def _parse_number(value) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip().replace(",", "")
    if text == "" or text.lower() in {"nan", "none", "null"}:
        return None
    return float(text)


def _latest_raw_dir(source: str) -> Path:
    base = DATA_RAW_DIR / source
    stamped = sorted([p for p in base.iterdir() if p.is_dir()], reverse=True)
    if not stamped:
        raise FileNotFoundError(f"No raw downloads under {base}")
    return stamped[0]


def load_ntpf_hospital_files(care_type: str = "OP") -> pd.DataFrame:
    raw_dir = _latest_raw_dir("ntpf")
    frames: list[pd.DataFrame] = []
    for path in sorted(raw_dir.glob(f"{care_type}_hospital_*.csv")):
        df = pd.read_csv(path, encoding="utf-8-sig")
        rename = {
            "ArchiveDate": "archive_date",
            "Adult_Child": "adult_child",
            "HospitalName": "hospital_name",
            "0-6 Months": "waiting_0_6",
            "6-12 Months": "waiting_6_12",
            "12-18 Months": "waiting_12_18",
            "18 Months +": "waiting_18_plus",
            "Total": "total_waiting",
        }
        missing = set(rename) - set(df.columns)
        if missing:
            raise ValueError(f"{path.name} missing columns: {missing}")
        df = df.rename(columns=rename)
        for col in BAND_COLS:
            df[col] = df[col].map(_parse_number)
        df["archive_date"] = pd.to_datetime(df["archive_date"], dayfirst=True, format="mixed")
        df["care_type"] = care_type
        df["grain"] = "hospital"
        df["source_file"] = path.name
        df["schema_version"] = "opendata_v1"
        frames.append(df[list(rename.values()) + ["care_type", "grain", "source_file", "schema_version"]])
    if not frames:
        raise FileNotFoundError(f"No {care_type} hospital CSVs in {raw_dir}")
    out = pd.concat(frames, ignore_index=True)
    out = out.drop_duplicates(
        subset=["archive_date", "adult_child", "hospital_name", "care_type"], keep="last"
    )
    return out.sort_values(["archive_date", "hospital_name", "adult_child"]).reset_index(drop=True)


def aggregate_national(hospital_df: pd.DataFrame) -> pd.DataFrame:
    """Sum hospitals to national totals by archive_date, adult_child, care_type."""
    group_cols = ["archive_date", "adult_child", "care_type", "schema_version"]
    agg = (
        hospital_df.groupby(group_cols, as_index=False)[BAND_COLS]
        .sum(min_count=1)
        .assign(grain="national", hospital_name="National")
    )
    # Adult + Child combined
    all_rows = (
        hospital_df.groupby(["archive_date", "care_type", "schema_version"], as_index=False)[BAND_COLS]
        .sum(min_count=1)
        .assign(adult_child="All", grain="national", hospital_name="National")
    )
    out = pd.concat([agg, all_rows], ignore_index=True)
    return out.sort_values(["archive_date", "adult_child"]).reset_index(drop=True)


def detect_month_gaps(national_df: pd.DataFrame, adult_child: str = "All") -> pd.DataFrame:
    series = national_df[national_df["adult_child"] == adult_child].copy()
    series["month"] = series["archive_date"].dt.to_period("M").dt.to_timestamp()
    if series.empty:
        return pd.DataFrame(columns=["month", "is_missing"])
    full = pd.period_range(series["month"].min(), series["month"].max(), freq="M").to_timestamp()
    present = set(series["month"])
    return pd.DataFrame(
        {"month": full, "is_missing": [m not in present for m in full]}
    )


def process_ntpf(care_types: list[str] | None = None) -> dict[str, Path]:
    ensure_dirs()
    care_types = care_types or ["OP", "IPDC"]
    written: dict[str, Path] = {}
    for care in care_types:
        try:
            hospital = load_ntpf_hospital_files(care)
        except FileNotFoundError:
            logger.warning("Skipping %s — no hospital files", care)
            continue
        national = aggregate_national(hospital)
        h_path = DATA_PROCESSED_DIR / f"ntpf_{care.lower()}_hospital.parquet"
        n_path = DATA_PROCESSED_DIR / f"ntpf_{care.lower()}_national.parquet"
        # Also write CSV samples (small national) for git
        hospital.to_parquet(h_path, index=False)
        national.to_parquet(n_path, index=False)
        sample = national[national["adult_child"] == "All"].copy()
        sample_path = DATA_PROCESSED_DIR / "samples" / f"ntpf_{care.lower()}_national_all.csv"
        sample_path.parent.mkdir(parents=True, exist_ok=True)
        sample.to_csv(sample_path, index=False)
        written[f"{care}_hospital"] = h_path
        written[f"{care}_national"] = n_path
        written[f"{care}_sample"] = sample_path
        gaps = detect_month_gaps(national, "All")
        gap_path = DATA_PROCESSED_DIR / f"ntpf_{care.lower()}_month_gaps.csv"
        gaps.to_csv(gap_path, index=False)
        written[f"{care}_gaps"] = gap_path
        logger.info(
            "%s hospital rows=%d national rows=%d months(All)=%d missing=%d",
            care,
            len(hospital),
            len(national),
            (~gaps["is_missing"]).sum() if not gaps.empty else 0,
            gaps["is_missing"].sum() if not gaps.empty else 0,
        )
    return written
