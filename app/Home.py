"""Streamlit entry — Executive Overview."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"

st.set_page_config(page_title="Healthcare Demand Analytics", layout="wide")
st.title("Irish Healthcare Demand Analytics")
st.caption(
    "Public open data only. Forecasting is limited to NTPF monthly waiting lists; "
    "hospital discharges and bed-days are descriptive/diagnostic."
)

summary_path = REPORTS / "forecast_summary.json"
dq_path = REPORTS / "data_quality_report.json"
op_path = PROCESSED / "ntpf_op_national.parquet"

cols = st.columns(4)
if op_path.exists():
    op = pd.read_parquet(op_path)
    all_rows = op[op["adult_child"] == "All"].sort_values("archive_date")
    latest = all_rows.iloc[-1]
    prev = all_rows.iloc[-2] if len(all_rows) > 1 else latest
    cols[0].metric(
        "Latest OP national waiting list",
        f"{int(latest['total_waiting']):,}",
        f"{int(latest['total_waiting'] - prev['total_waiting']):+,}",
    )
    cols[1].metric("Latest archive date", str(pd.to_datetime(latest["archive_date"]).date()))
    cols[2].metric("Months in series (All)", f"{all_rows['archive_date'].dt.to_period('M').nunique()}")
else:
    st.warning("Processed OP national data not found. Run: python -m src.pipeline")

if summary_path.exists():
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    best = summary.get("best_test_by_mae") or {}
    cols[3].metric(
        "Best test model (MAE)",
        best.get("model", "n/a"),
        f"MAE {best['mae']:.0f}" if best else None,
    )

st.subheader("Outpatient national waiting-list trend")
if op_path.exists():
    fig = px.line(
        all_rows,
        x="archive_date",
        y="total_waiting",
        labels={"archive_date": "Archive date", "total_waiting": "Patients waiting"},
    )
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Sources and licences")
st.markdown(
    """
- **NTPF Open Data** — waiting lists (PSI re-use S.I. 279/2005)
- **JQ12 / KTA30** — Department of Health (CC BY 4.0)
- **HIPE03 / HIPE06** — HSE via CSO PxStat (CC BY 4.0)
"""
)

if dq_path.exists():
    with st.expander("Latest data quality snapshot"):
        st.json(json.loads(dq_path.read_text(encoding="utf-8")))
