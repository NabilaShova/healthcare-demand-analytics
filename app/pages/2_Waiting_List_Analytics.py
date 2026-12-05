"""Waiting list analytics from NTPF open data."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st
from data_access import PROCESSED, load_table
from hda_ui import BAND_COLORS, BAND_LABELS, chart, configure

configure("Waiting List Analytics")
st.title("Waiting List Analytics")

care = st.sidebar.selectbox("Care type", ["OP", "IPDC"])
adult = st.sidebar.selectbox("Adult / Child / All", ["All", "Adult", "Child"])

sample_name = "ntpf_op_national_all.csv" if care == "OP" else "ntpf_ipdc_national_all.csv"
national = load_table(f"ntpf_{care.lower()}_national.parquet", sample_name)
hospital = load_table(f"ntpf_{care.lower()}_hospital.parquet")

if national is None:
    st.warning("National processed file missing. Run the pipeline.")
    st.stop()

chosen = national[national["adult_child"] == adult].sort_values("archive_date").copy()
if chosen.empty:
    st.warning(f"No {adult} rows in the {care} series currently loaded. Choose All, or run the pipeline for the Adult and Child splits.")
    st.stop()

latest = chosen.iloc[-1]
previous = chosen.iloc[-2] if len(chosen) > 1 else latest
total = float(latest["total_waiting"])
long_share = 100 * float(latest["waiting_18_plus"]) / total if total else 0
metrics = st.columns(4)
metrics[0].metric(f"{care} waiting list ({adult})", f"{int(total):,}")
metrics[1].metric(
    "Change vs previous archive",
    f"{int(total - float(previous['total_waiting'])):+,}",
)
metrics[2].metric("Share waiting 18+ months", f"{long_share:.1f}%")
metrics[3].metric("Archive date", str(pd.to_datetime(latest["archive_date"]).date()))

st.subheader(f"{care} national total")
plotted = chosen
gap_path = PROCESSED / f"ntpf_{care.lower()}_month_gaps.csv"
unpublished = pd.Series(dtype="datetime64[ns]")
if gap_path.exists():
    gap_months = pd.read_csv(gap_path, parse_dates=["month"])
    unpublished = gap_months.loc[gap_months["is_missing"], "month"]
    if not unpublished.empty:
        blanks = pd.DataFrame({"archive_date": unpublished, "total_waiting": float("nan")})
        plotted = pd.concat([chosen, blanks], ignore_index=True).sort_values("archive_date")
trend = px.line(
    plotted,
    x="archive_date",
    y="total_waiting",
    markers=True,
    labels={"archive_date": "Archive date", "total_waiting": "Patients waiting"},
)
trend.update_traces(line={"width": 3}, connectgaps=False)
chart(trend)
if not unpublished.empty:
    st.caption(
        "NTPF did not publish an archive for "
        + ", ".join(pd.to_datetime(unpublished).dt.strftime("%B %Y"))
        + ". That month is left blank."
    )

bands = chosen.melt(
    id_vars=["archive_date"],
    value_vars=list(BAND_LABELS),
    var_name="band",
    value_name="patients",
)
bands["band"] = bands["band"].map(BAND_LABELS)
band_col, share_col = st.columns(2)
with band_col:
    st.subheader("Patients by waiting-time band")
    area = px.area(
        bands,
        x="archive_date",
        y="patients",
        color="band",
        color_discrete_map=BAND_COLORS,
        labels={"archive_date": "Archive date", "patients": "Patients", "band": "Band"},
    )
    chart(area, height=400)
with share_col:
    st.subheader("Band share of the stock")
    shares = bands.copy()
    shares["share"] = shares["patients"] / shares.groupby("archive_date")["patients"].transform("sum")
    share_chart = px.area(
        shares,
        x="archive_date",
        y="share",
        color="band",
        color_discrete_map=BAND_COLORS,
        labels={"archive_date": "Archive date", "share": "Share of stock", "band": "Band"},
    )
    share_chart.update_yaxes(tickformat=".0%")
    chart(share_chart, height=400)

if hospital is not None:
    latest_date = hospital["archive_date"].max()
    snap = hospital[hospital["archive_date"] == latest_date]
    if adult != "All" and "adult_child" in snap.columns:
        snap = snap[snap["adult_child"] == adult]
    snap = (
        snap.groupby("hospital_name", as_index=False)["total_waiting"]
        .sum()
        .sort_values("total_waiting", ascending=False)
        .head(15)
    )
    st.subheader(f"Largest hospital stocks on {pd.to_datetime(latest_date).date()}")
    ranking = px.bar(
        snap,
        x="total_waiting",
        y="hospital_name",
        orientation="h",
        labels={"total_waiting": "Patients waiting", "hospital_name": "Hospital"},
    )
    ranking.update_yaxes(categoryorder="total ascending")
    chart(ranking, height=520)

