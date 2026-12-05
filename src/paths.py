"""Project path helpers (Windows- and Linux-friendly)."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def _path_from_env(key: str, default: Path) -> Path:
    value = os.getenv(key)
    if not value:
        return default
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


DATA_RAW_DIR = _path_from_env("DATA_RAW_DIR", ROOT / "data" / "raw")
DATA_PROCESSED_DIR = _path_from_env("DATA_PROCESSED_DIR", ROOT / "data" / "processed")
REPORTS_DIR = _path_from_env("REPORTS_DIR", ROOT / "reports")
CONFIGS_DIR = ROOT / "configs"
SQL_DIR = ROOT / "sql"
FIGURES_DIR = REPORTS_DIR / "figures"
LOGS_DIR = REPORTS_DIR / "logs"


def ensure_dirs() -> None:
    for path in (
        DATA_RAW_DIR,
        DATA_PROCESSED_DIR,
        DATA_PROCESSED_DIR / "samples",
        FIGURES_DIR,
        LOGS_DIR,
    ):
        path.mkdir(parents=True, exist_ok=True)
