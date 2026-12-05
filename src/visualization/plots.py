"""Static figures written from processed data (real runs only)."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from src.paths import DATA_PROCESSED_DIR, FIGURES_DIR, ensure_dirs

logger = logging.getLogger(__name__)
sns.set_theme(style="whitegrid")


def write_standard_figures() -> list[Path]:
    ensure_dirs()
    written: list[Path] = []

    op = pd.read_parquet(DATA_PROCESSED_DIR / "ntpf_op_national.parquet")
    all_rows = op[op["adult_child"] == "All"].sort_values("archive_date")
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(all_rows["archive_date"], all_rows["total_waiting"], color="#1f4e79", lw=2)
    ax.set_title("NTPF outpatient national waiting list (Adult + Child)")
    ax.set_ylabel("Patients waiting")
    ax.set_xlabel("Archive date")
    fig.tight_layout()
    path = FIGURES_DIR / "op_national_trend.png"
    fig.savefig(path, dpi=140)
    plt.close(fig)
    written.append(path)

    # Time-band stacked area for All
    band = all_rows.set_index("archive_date")[
        ["waiting_0_6", "waiting_6_12", "waiting_12_18", "waiting_18_plus"]
    ]
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.stackplot(
        band.index,
        band["waiting_0_6"],
        band["waiting_6_12"],
        band["waiting_12_18"],
        band["waiting_18_plus"],
        labels=["0-6m", "6-12m", "12-18m", "18m+"],
        alpha=0.85,
    )
    ax.legend(loc="upper left")
    ax.set_title("OP national waiting-time band composition")
    ax.set_ylabel("Patients waiting")
    fig.tight_layout()
    path = FIGURES_DIR / "op_national_bands.png"
    fig.savefig(path, dpi=140)
    plt.close(fig)
    written.append(path)

    # Hospital latest snapshot (top 15)
    hosp = pd.read_parquet(DATA_PROCESSED_DIR / "ntpf_op_hospital.parquet")
    latest = hosp["archive_date"].max()
    snap = (
        hosp[hosp["archive_date"] == latest]
        .groupby("hospital_name", as_index=False)["total_waiting"]
        .sum()
        .sort_values("total_waiting", ascending=False)
        .head(15)
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=snap, y="hospital_name", x="total_waiting", ax=ax, color="#2e75b6")
    ax.set_title(f"Top 15 hospitals by OP waiting list ({latest.date()})")
    ax.set_xlabel("Patients waiting")
    ax.set_ylabel("")
    fig.tight_layout()
    path = FIGURES_DIR / "op_hospital_top15.png"
    fig.savefig(path, dpi=140)
    plt.close(fig)
    written.append(path)

    # JQ12 discharges
    jq = pd.read_parquet(DATA_PROCESSED_DIR / "jq12_hospital_activities.parquet")
    disc = jq[jq["measure"] == "DISCHARGES"].sort_values("year")
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(disc["year"], disc["value"], marker="o", color="#7f3f00")
    breaks = disc[disc["break_flag"]]
    if not breaks.empty:
        ax.scatter(breaks["year"], breaks["value"], color="red", zorder=5, label="Break flag B")
        ax.legend()
    ax.set_title("JQ12 inpatient discharges (annual, descriptive)")
    ax.set_ylabel("Discharges")
    fig.tight_layout()
    path = FIGURES_DIR / "jq12_discharges.png"
    fig.savefig(path, dpi=140)
    plt.close(fig)
    written.append(path)

    # KTA30 bed days
    kta = pd.read_parquet(DATA_PROCESSED_DIR / "kta30_summary.parquet")
    bed = kta[kta["measure_label"].str.contains("bed-days used", case=False, na=False)].sort_values(
        "year"
    )
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(bed["year"], bed["value"], marker="o", color="#548235")
    ax.set_title("KTA30 total inpatient bed-days used (annual, descriptive)")
    ax.set_ylabel("Bed-days")
    fig.tight_layout()
    path = FIGURES_DIR / "kta30_bed_days.png"
    fig.savefig(path, dpi=140)
    plt.close(fig)
    written.append(path)

    logger.info("Wrote %d figures", len(written))
    return written
