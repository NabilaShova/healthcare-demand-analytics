"""Streamlit entry — Executive Overview."""

from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import streamlit as st
from data_access import REPORTS, load_table
from hda_ui import BAND_COLORS, BAND_LABELS, MONTHS, chart, configure

configure("Healthcare Demand Analytics")
st.title("Irish Healthcare Demand Analytics")
st.caption(
    "Public open data for hospital waiting lists and annual activity. "
    "Forecasting uses the monthly outpatient waiting-list stock. "
    "Discharges and bed-days stay in the descriptive analysis."
)

op = load_table("ntpf_op_national.parquet", "ntpf_op_national_all.csv")
ipdc = load_table("ntpf_ipdc_national.parquet", "ntpf_ipdc_national_all.csv")
jq = load_table("jq12_hospital_activities.parquet", "jq12_hospital_activities.csv")
summary_path = REPORTS / "forecast_summary.json"
summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}

if op is None:
    st.warning("Outpatient national series not found. Run: python -m src.pipeline")
    st.stop()

all_rows = op[op["adult_child"] == "All"].sort_values("archive_date").copy()
latest = all_rows.iloc[-1]
previous = all_rows.iloc[-2] if len(all_rows) > 1 else latest
latest_total = int(latest["total_waiting"])
delta = int(latest["total_waiting"] - previous["total_waiting"])
long_wait_share = 100 * float(latest["waiting_18_plus"]) / latest_total if latest_total else 0

metrics = st.columns(4)
metrics[0].metric("Latest outpatient waiting list", f"{latest_total:,}", f"{delta:+,} vs previous month")
metrics[1].metric("Latest archive date", str(pd.to_datetime(latest["archive_date"]).date()))
metrics[2].metric("Share waiting 18+ months", f"{long_wait_share:.1f}%")
best_test = summary.get("best_test_by_mae") or {}
metrics[3].metric(
    "Best test model",
    best_test.get("model", "n/a"),
    f"MAE {best_test['mae']:,.0f}" if best_test else None,
)

trend_col, mix_col = st.columns([1.45, 1])
with trend_col:
    st.subheader("Outpatient national stock")
    trend = px.line(
        all_rows,
        x="archive_date",
        y="total_waiting",
        markers=True,
        labels={"archive_date": "Archive date", "total_waiting": "Patients waiting"},
    )
    trend.update_traces(line={"width": 3})
    chart(trend, height=420)

with mix_col:
    st.subheader("Latest waiting-time mix")
    mix = pd.DataFrame(
        {
            "Band": [BAND_LABELS[column] for column in BAND_LABELS],
            "Patients": [float(latest[column]) for column in BAND_LABELS],
        }
    )
    donut = px.pie(
        mix,
        names="Band",
        values="Patients",
        color="Band",
        color_discrete_map=BAND_COLORS,
        hole=0.58,
    )
    donut.update_traces(textposition="outside", textinfo="label+percent")
    chart(donut, height=420)

st.subheader("Seasonality and year-end level")
all_rows["calendar_month"] = all_rows["archive_date"].dt.strftime("%b")
all_rows["year"] = all_rows["archive_date"].dt.year.astype(str)
season_col, year_col = st.columns(2)
with season_col:
    seasonal = px.line(
        all_rows,
        x="calendar_month",
        y="total_waiting",
        color="year",
        markers=True,
        category_orders={"calendar_month": MONTHS},
        labels={"calendar_month": "Month", "total_waiting": "Patients waiting", "year": "Year"},
    )
    chart(seasonal, height=380)
with year_col:
    year_end = (
        all_rows.sort_values("archive_date")
        .groupby("year", as_index=False)
        .tail(1)
    )
    yearly = px.bar(
        year_end,
        x="year",
        y="total_waiting",
        text="total_waiting",
        labels={"year": "Year", "total_waiting": "Last observed stock"},
    )
    yearly.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
    chart(yearly, height=380)

if jq is not None:
    st.subheader("Annual hospital activity beside the waiting list")
    discharges = jq[jq["measure"] == "DISCHARGES"].sort_values("year")
    bed_days = jq[jq["measure"] == "BEDDAYTOT"].sort_values("year")
    left, right = st.columns(2)
    with left:
        discharge_chart = px.bar(
            discharges,
            x="year",
            y="value",
            labels={"year": "Year", "value": "Inpatient discharges"},
        )
        chart(discharge_chart, height=340)
    with right:
        bed_chart = px.line(
            bed_days,
            x="year",
            y="value",
            markers=True,
            labels={"year": "Year", "value": "Curative bed-days"},
        )
        chart(bed_chart, height=340)
    st.caption("JQ12 is an annual series with a 2020 definition break. It is not a forecast input.")

if ipdc is not None and not ipdc.empty:
    ipdc_all = ipdc[ipdc["adult_child"] == "All"].sort_values("archive_date")
    if not ipdc_all.empty:
        st.subheader("Inpatient and day-case waiting list")
        ipdc_chart = px.line(
            ipdc_all,
            x="archive_date",
            y="total_waiting",
            markers=True,
            labels={"archive_date": "Archive date", "total_waiting": "Patients waiting"},
        )
        chart(ipdc_chart, height=320)

st.subheader("Sources")
st.dataframe(
    pd.DataFrame(
        [
            ["NTPF open data", "Monthly waiting-list stock", "PSI re-use, S.I. 279/2005"],
            ["JQ12 and KTA30", "Annual hospital activity", "Department of Health, CC BY 4.0"],
            ["HIPE03 and HIPE06", "Annual discharges and bed-days", "HSE via CSO PxStat, CC BY 4.0"],
        ],
        columns=["Source", "Role in this study", "Licence"],
    ),
    hide_index=True,
    width="stretch",
)
