"""Load processed tables, falling back to the committed sample extracts."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
DOCS = ROOT / "docs"


def load_table(parquet_name: str, sample_name: str | None = None) -> pd.DataFrame | None:
    parquet_path = PROCESSED / parquet_name
    sample_path = PROCESSED / "samples" / sample_name if sample_name else None
    if parquet_path.exists():
        frame = pd.read_parquet(parquet_path)
        frame.attrs["data_source"] = "processed"
    elif sample_path is not None and sample_path.exists():
        frame = pd.read_csv(sample_path)
        frame.attrs["data_source"] = "sample"
    else:
        return None

    for column in ("archive_date", "month"):
        if column in frame.columns:
            frame[column] = pd.to_datetime(frame[column], errors="coerce")
    if "year" in frame.columns:
        frame["year"] = pd.to_numeric(frame["year"], errors="coerce")
    if "value" in frame.columns:
        frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    return frame


def using_sample(*frames: pd.DataFrame | None) -> bool:
    return any(frame is not None and frame.attrs.get("data_source") == "sample" for frame in frames)
