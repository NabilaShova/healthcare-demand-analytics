"""Predictive analytics — NTPF monthly waiting lists only."""

from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import streamlit as st
from data_access import REPORTS
from hda_ui import chart, configure

configure("Predictive Analytics")
st.title("Predictive Analytics")
st.caption(
    "Chronological train, validation, and test on the NTPF outpatient national total. "
    "Annual discharges and bed-days are outside this forecast."
)

metrics_path = REPORTS / "forecast_metrics.csv"
preds_path = REPORTS / "forecast_predictions.csv"
summary_path = REPORTS / "forecast_summary.json"

if not metrics_path.exists() or not preds_path.exists():
    st.warning("Run forecasting first: python -m src.pipeline")
    st.stop()

metrics = pd.read_csv(metrics_path)
predictions = pd.read_csv(preds_path, parse_dates=["month"])
summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}

train_n = summary.get("train_n", "—")
validation_n = summary.get("validation_n", "—")
test_n = summary.get("test_n", "—")
best_validation = summary.get("best_validation_by_mae") or {}
best_test = summary.get("best_test_by_mae") or {}

st.subheader("Evaluation design")
cards = st.columns(5)
cards[0].metric("Train months", train_n, f"through {summary.get('train_end', '—')}")
cards[1].metric("Validation months", validation_n, f"through {summary.get('validation_end', '—')}")
cards[2].metric("Test months", test_n)
cards[3].metric(
    "Best validation model",
    best_validation.get("model", "—"),
    f"MAE {best_validation['mae']:,.0f}" if best_validation else None,
)
cards[4].metric(
    "Best test model",
    best_test.get("model", "—"),
    f"MAE {best_test['mae']:,.0f}" if best_test else None,
)

test_order = (
    metrics.loc[metrics["split"] == "test"]
    .sort_values("mae")["model"]
    .tolist()
)
error_col, mape_col = st.columns(2)
with error_col:
    st.subheader("Absolute error")
    mae_chart = px.bar(
        metrics,
        x="model",
        y="mae",
        color="split",
        barmode="group",
        category_orders={"model": test_order, "split": ["validation", "test"]},
        labels={"model": "Model", "mae": "MAE (patients)", "split": "Split"},
    )
    chart(mae_chart, height=400)
with mape_col:
    st.subheader("Percentage error")
    mape_chart = px.bar(
        metrics,
        x="model",
        y="mape",
        color="split",
        barmode="group",
        category_orders={"model": test_order, "split": ["validation", "test"]},
        labels={"model": "Model", "mape": "MAPE (%)", "split": "Split"},
    )
    chart(mape_chart, height=400)

st.subheader("Metrics")
display = metrics.sort_values(["split", "mae"]).copy()
display["mae"] = display["mae"].round(1)
display["rmse"] = display["rmse"].round(1)
display["mape"] = display["mape"].round(2)
st.dataframe(
    display,
    hide_index=True,
    width="stretch",
    column_config={
        "mae": st.column_config.NumberColumn("MAE", format=",.1f"),
        "rmse": st.column_config.NumberColumn("RMSE", format=",.1f"),
        "mape": st.column_config.NumberColumn("MAPE (%)", format="%.2f"),
        "n": "Months",
        "model": "Model",
        "split": "Split",
    },
)

split = st.selectbox("Prediction window", sorted(predictions["split"].unique()))
window = predictions[predictions["split"] == split].copy()
st.subheader(f"Actual stock and model predictions — {split}")
forecast = px.line(
    window,
    x="month",
    y="y_pred",
    color="model",
    labels={"month": "Month", "y_pred": "Patients", "model": "Model"},
)
actual = window.drop_duplicates("month")
forecast.add_scatter(
    x=actual["month"],
    y=actual["y_true"],
    mode="lines+markers",
    name="Actual",
    line={"color": "#142222", "width": 3},
)
chart(forecast, height=460)

residual_box_col, residual_time_col = st.columns(2)
with residual_box_col:
    st.subheader("Residual spread")
    boxes = px.box(
        window,
        x="model",
        y="residual",
        color="model",
        points="all",
        labels={"model": "Model", "residual": "Actual − predicted"},
    )
    boxes.update_layout(showlegend=False)
    chart(boxes, height=400)
with residual_time_col:
    st.subheader("Residual over time")
    residual_line = px.line(
        window,
        x="month",
        y="residual",
        color="model",
        markers=True,
        labels={"month": "Month", "residual": "Actual − predicted", "model": "Model"},
    )
    residual_line.add_hline(y=0, line_dash="dot", line_color="#8AA0A0")
    chart(residual_line, height=400)

st.markdown(
    """
Seasonal naive, moving average, ETS, and SARIMA are fit on every run.
Random forest is fit when the training window meets the configured minimum length.
The lowest MAE is reported as the leader for that split, including when the leader is the seasonal naive baseline.
"""
)
