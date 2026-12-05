"""Streamlit entry — Executive Overview."""

from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from data_access import REPORTS, load_table
from hda_ui import ACCENT, BAND_COLORS, BAND_LABELS, chart, configure

MODEL_LABELS = {
    "ets": "ETS",
    "sarima": "SARIMA",
    "moving_average": "Moving avg",
    "seasonal_naive": "Seas. naive",
    "random_forest": "Rand. forest",
}
MODEL_ORDER = ["ETS", "SARIMA", "Moving avg", "Seas. naive", "Rand. forest"]


def _waiting_list_figure(frame: pd.DataFrame, forecast_summary: dict) -> go.Figure:
    series = frame.sort_values("archive_date").copy()
    series["month"] = series["archive_date"].dt.to_period("M").dt.to_timestamp()
    gap = pd.Timestamp("2021-06-01")
    if gap not in set(series["month"]):
        series = pd.concat(
            [series, pd.DataFrame({"archive_date": [gap], "total_waiting": [float("nan")], "month": [gap]})],
            ignore_index=True,
        ).sort_values("archive_date")

    figure = go.Figure()
    start = series["archive_date"].min()
    end = series["archive_date"].max()
    train_end = pd.Timestamp(str(forecast_summary.get("train_end", "2024-12")) + "-01") + pd.offsets.MonthEnd(0)
    validation_end = (
        pd.Timestamp(str(forecast_summary.get("validation_end", "2025-12")) + "-01") + pd.offsets.MonthEnd(0)
    )
    figure.add_vrect(x0=start, x1=train_end, fillcolor="rgba(37,99,235,0.08)", line_width=0, layer="below")
    figure.add_vrect(
        x0=train_end, x1=validation_end, fillcolor="rgba(180,83,9,0.09)", line_width=0, layer="below"
    )
    figure.add_vrect(x0=validation_end, x1=end, fillcolor="rgba(15,118,110,0.12)", line_width=0, layer="below")
    figure.add_trace(
        go.Scatter(
            x=series["archive_date"],
            y=series["total_waiting"],
            mode="lines",
            name="Waiting list",
            line={"color": ACCENT, "width": 2.25},
            connectgaps=False,
        )
    )
    known = series.dropna(subset=["total_waiting"])
    before = known[known["archive_date"] < gap]
    after = known[known["archive_date"] > gap]
    if not before.empty and not after.empty:
        figure.add_trace(
            go.Scatter(
                x=[before.iloc[-1]["archive_date"], after.iloc[0]["archive_date"]],
                y=[before.iloc[-1]["total_waiting"], after.iloc[0]["total_waiting"]],
                mode="lines",
                line={"color": ACCENT, "width": 1.5, "dash": "dot"},
                showlegend=False,
                hoverinfo="skip",
            )
        )
    if not known.empty:
        last = known.iloc[-1]
        figure.add_trace(
            go.Scatter(
                x=[last["archive_date"]],
                y=[last["total_waiting"]],
                mode="markers",
                marker={"color": ACCENT, "size": 8},
                showlegend=False,
                hoverinfo="skip",
            )
        )
    note = {"size": 11, "color": "#656d76"}
    figure.add_annotation(x=start, y=1.08, yref="paper", text="Train", showarrow=False, font=note)
    figure.add_annotation(
        x=train_end, y=1.08, yref="paper", text="Validation", showarrow=False, xanchor="left", font=note
    )
    figure.add_annotation(
        x=validation_end, y=1.08, yref="paper", text="Test", showarrow=False, xanchor="left", font=note
    )
    figure.update_layout(showlegend=False, margin={"t": 36})
    figure.update_yaxes(title=None)
    figure.update_xaxes(title=None)
    return figure


configure("Healthcare Demand Analytics")

op = load_table("ntpf_op_national.parquet", "ntpf_op_national_all.csv")
summary_path = REPORTS / "forecast_summary.json"
metrics_path = REPORTS / "forecast_metrics.csv"
summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
forecast_metrics = pd.read_csv(metrics_path) if metrics_path.exists() else pd.DataFrame()

if op is None:
    st.warning("Outpatient national series not found. Run: python -m src.pipeline")
    st.stop()

all_rows = op[op["adult_child"] == "All"].sort_values("archive_date").copy()
latest = all_rows.iloc[-1]
latest_total = int(latest["total_waiting"])
long_wait_share = 100 * float(latest["waiting_18_plus"]) / latest_total if latest_total else 0
start_label = pd.to_datetime(all_rows["archive_date"].iloc[0]).strftime("%b %Y")
end_label = pd.to_datetime(latest["archive_date"]).strftime("%b %Y")

ets_test = forecast_metrics[
    (forecast_metrics.get("model") == "ets") & (forecast_metrics.get("split") == "test")
] if not forecast_metrics.empty else pd.DataFrame()
test_mape = float(ets_test.iloc[0]["mape"]) if not ets_test.empty else None

st.title("Irish Healthcare Demand Analytics")
st.caption(f"NTPF national outpatient stock · {start_label} – {end_label} · Adult and child combined")

cards = st.columns(4)
cards[0].metric("Latest waiting list", f"{latest_total:,}")
cards[1].metric("Latest archive month", end_label)
cards[2].metric("Waiting 18+ months", f"{long_wait_share:.1f}%")
cards[3].metric("Best test MAPE · ETS", f"{test_mape:.2f}%" if test_mape is not None else "—")

st.subheader("Outpatient waiting list")
st.caption("Dashed segment is June 2021. Shading marks train, validation, and test.")
chart(_waiting_list_figure(all_rows, summary), height=380)

mix_col, mape_col = st.columns(2)
with mix_col:
    st.subheader("Latest wait-time mix")
    st.caption(f"Share of {latest_total:,} · {end_label}")
    mix = pd.DataFrame(
        {
            "Band": [BAND_LABELS[column] for column in BAND_LABELS],
            "Patients": [float(latest[column]) for column in BAND_LABELS],
        }
    )
    mix["Share"] = mix["Patients"] / mix["Patients"].sum()
    mix["Row"] = "Latest"
    mix_chart = px.bar(
        mix,
        x="Share",
        y="Row",
        color="Band",
        orientation="h",
        color_discrete_map=BAND_COLORS,
    )
    mix_chart.update_layout(
        barmode="stack",
        bargap=0,
        yaxis_title=None,
        xaxis_title=None,
        legend_title_text=None,
        margin={"l": 8, "r": 8, "t": 8, "b": 8},
    )
    mix_chart.update_xaxes(tickformat=".0%", range=[0, 1])
    mix_chart.update_yaxes(showticklabels=False)
    chart(mix_chart, height=180)
    share_table = mix.copy()
    share_table["Share"] = (share_table["Share"] * 100).round(1)
    st.dataframe(
        share_table[["Band", "Share"]],
        hide_index=True,
        width="stretch",
        column_config={"Share": st.column_config.NumberColumn("Share (%)", format="%.1f")},
    )
    st.caption("Waiting time is a stock of people still waiting, not treatments.")

with mape_col:
    st.subheader("Forecast MAPE by split")
    if forecast_metrics.empty:
        st.info("Forecast metrics are not available yet.")
    else:
        mape = forecast_metrics.copy()
        mape["Model"] = mape["model"].map(MODEL_LABELS).fillna(mape["model"])
        mape["Split"] = mape["split"].str.title()
        mape_chart = px.bar(
            mape,
            x="mape",
            y="Model",
            color="Split",
            barmode="group",
            orientation="h",
            category_orders={"Model": MODEL_ORDER, "Split": ["Validation", "Test"]},
            color_discrete_map={"Validation": "#94a3b8", "Test": ACCENT},
            labels={"mape": "MAPE (%)", "Model": ""},
        )
        mape_chart.update_layout(legend_title_text=None, yaxis={"categoryorder": "array", "categoryarray": MODEL_ORDER[::-1]})
        chart(mape_chart, height=320)

jq = load_table("jq12_hospital_activities.parquet", "jq12_hospital_activities.csv")
if jq is not None:
    st.subheader("Annual activity beside the waiting list")
    discharges = jq[jq["measure"] == "DISCHARGES"].sort_values("year")
    bed_days = jq[jq["measure"] == "BEDDAYTOT"].sort_values("year")
    left, right = st.columns(2)
    with left:
        chart(
            px.bar(discharges, x="year", y="value", labels={"year": "Year", "value": "Inpatient discharges"}),
            height=300,
        )
    with right:
        chart(
            px.line(
                bed_days,
                x="year",
                y="value",
                markers=True,
                labels={"year": "Year", "value": "Curative bed-days"},
            ),
            height=300,
        )
