"""Waiting list analytics from NTPF open data."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"

st.set_page_config(page_title="Waiting List Analytics", layout="wide")
st.title("Waiting List Analytics")

care = st.sidebar.selectbox("Care type", ["OP", "IPDC"])
adult = st.sidebar.selectbox("Adult / Child / All", ["All", "Adult", "Child"])

n_path = PROCESSED / f"ntpf_{care.lower()}_national.parquet"
h_path = PROCESSED / f"ntpf_{care.lower()}_hospital.parquet"

if not n_path.exists():
    st.warning("National processed file missing. Run the pipeline.")
    st.stop()

national = pd.read_parquet(n_path)
national = national[national["adult_child"] == adult].sort_values("archive_date")

st.subheader(f"{care} national total ({adult})")
fig = px.line(national, x="archive_date", y="total_waiting")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Waiting-time bands")
band_cols = ["waiting_0_6", "waiting_6_12", "waiting_12_18", "waiting_18_plus"]
long = national.melt(
    id_vars=["archive_date"],
    value_vars=band_cols,
    var_name="band",
    value_name="patients",
)
st.plotly_chart(
    px.area(long, x="archive_date", y="patients", color="band"),
    use_container_width=True,
)

if h_path.exists():
    hosp = pd.read_parquet(h_path)
    latest = hosp["archive_date"].max()
    snap = (
        hosp[hosp["archive_date"] == latest]
        .groupby("hospital_name", as_index=False)["total_waiting"]
        .sum()
        .sort_values("total_waiting", ascending=False)
        .head(20)
    )
    st.subheader(f"Top hospitals on {pd.to_datetime(latest).date()}")
    st.plotly_chart(
        px.bar(snap, x="total_waiting", y="hospital_name", orientation="h"),
        use_container_width=True,
    )

gaps_path = PROCESSED / f"ntpf_{care.lower()}_month_gaps.csv"
if gaps_path.exists():
    gaps = pd.read_csv(gaps_path, parse_dates=["month"])
    missing = gaps[gaps["is_missing"]]
    st.subheader("Missing months in span")
    st.dataframe(missing, hide_index=True)
