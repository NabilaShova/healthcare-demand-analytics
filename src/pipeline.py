"""End-to-end pipeline: ingest → clean → forecast → load → quality report."""

from __future__ import annotations

import logging
import sys

from src.analysis.quality import build_quality_report
from src.cleaning.activity import process_activity
from src.cleaning.ntpf import process_ntpf
from src.forecasting.models import run_forecasting
from src.ingestion.download import ingest_all
from src.load_db import load_all
from src.paths import ensure_dirs
from src.visualization.plots import write_standard_figures


def main(force_download: bool = True) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stdout,
    )
    ensure_dirs()
    logging.info("=== Ingest ===")
    ingest_all(force=force_download)
    logging.info("=== Clean NTPF ===")
    process_ntpf(["OP", "IPDC"])
    logging.info("=== Clean activity ===")
    process_activity()
    logging.info("=== Forecast ===")
    run_forecasting()
    logging.info("=== Load PostgreSQL ===")
    load_all()
    logging.info("=== Figures ===")
    write_standard_figures()
    logging.info("=== Quality report ===")
    build_quality_report()
    logging.info("Pipeline complete")


if __name__ == "__main__":
    force = "--no-force" not in sys.argv
    main(force_download=force)
