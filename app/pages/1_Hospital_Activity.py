"""Hospital activity — descriptive / diagnostic only."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text

from src.db import get_engine

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"

st.set_page_config(page_title="Hospital Activity", layout="wide")
st.title("Hospital Activity")
st.info(
    "Annual series only (JQ12, KTA30, HIPE). These are not used for chronological "
    "forecasting in this project."
)

jq_path = PROCESSED / "jq12_hospital_activities.parquet"
kta_path = PROCESSED / "kta30_summary.parquet"

if jq_path.exists():
    jq = pd.read_parquet(jq_path)
    disc = jq[jq["measure"] == "DISCHARGES"].sort_values("year")
    st.subheader("JQ12 inpatient discharges")
    fig = px.line(disc, x="year", y="value", markers=True, labels={"value": "Discharges"})
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(disc[["year", "value", "flag", "flag_label", "break_flag"]], hide_index=True)

    bed = jq[jq["measure"] == "BEDDAYTOT"].sort_values("year")
    if not bed.empty:
        st.subheader("JQ12 curative total bed days")
        st.plotly_chart(
            px.line(bed, x="year", y="value", markers=True, labels={"value": "Bed days"}),
            use_container_width=True,
        )
else:
    st.warning("JQ12 processed file missing.")

if kta_path.exists():
    kta = pd.read_parquet(kta_path)
    st.subheader("KTA30 selected indicators")
    labels = [
        "Number of  inpatient discharges",
        "Number of inpatient discharges",
        "Total inpatient bed-days used",
        "Average length of stay for inpatients",
        "Number of acute inpatient beds",
    ]
    sub = kta[kta["measure_label"].isin(labels)].copy()
    if sub.empty:
        sub = kta
    st.plotly_chart(
        px.line(
            sub,
            x="year",
            y="value",
            color="measure_label",
            markers=True,
        ),
        use_container_width=True,
    )

st.subheader("SQL diagnostic join (PostgreSQL)")
try:
    engine = get_engine()
    sql = (ROOT / "sql" / "analysis" / "020_activity_diagnostics.sql").read_text(encoding="utf-8")
    with engine.connect() as conn:
        df = pd.read_sql(text(sql), conn)
    st.dataframe(df, hide_index=True)
except Exception as exc:  # noqa: BLE001
    st.warning(f"Could not run SQL diagnostics (is PostgreSQL loaded?): {exc}")
