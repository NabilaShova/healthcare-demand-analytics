"""Predictive analytics — NTPF monthly waiting lists only."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"
PROCESSED = ROOT / "data" / "processed"

st.set_page_config(page_title="Predictive Analytics", layout="wide")
st.title("Predictive Analytics")
st.caption(
    "Chronological train / validation / test on NTPF outpatient national totals. "
    "Discharges and bed-days are out of scope for forecasting."
)

metrics_path = REPORTS / "forecast_metrics.csv"
preds_path = REPORTS / "forecast_predictions.csv"
summary_path = REPORTS / "forecast_summary.json"

if not metrics_path.exists():
    st.warning("Run forecasting first: python -m src.pipeline")
    st.stop()

metrics = pd.read_csv(metrics_path)
preds = pd.read_csv(preds_path, parse_dates=["month"])
summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}

st.subheader("Split summary")
st.json(
    {
        "train_n": summary.get("train_n"),
        "validation_n": summary.get("validation_n"),
        "test_n": summary.get("test_n"),
        "train_end": summary.get("train_end"),
        "validation_end": summary.get("validation_end"),
        "best_validation_by_mae": summary.get("best_validation_by_mae"),
        "best_test_by_mae": summary.get("best_test_by_mae"),
    }
)

st.subheader("Metrics by model and split")
st.dataframe(
    metrics.sort_values(["split", "mae"]).style.format(
        {"mae": "{:.1f}", "rmse": "{:.1f}", "mape": "{:.2f}"}
    ),
    hide_index=True,
)

split = st.selectbox("Show predictions for split", sorted(preds["split"].unique()))
sub = preds[preds["split"] == split]
fig = px.line(sub, x="month", y="y_pred", color="model")
actual = sub.drop_duplicates("month")[["month", "y_true"]]
fig.add_scatter(x=actual["month"], y=actual["y_true"], mode="lines+markers", name="Actual")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Residuals")
st.plotly_chart(
    px.box(sub, x="model", y="residual", points="all"),
    use_container_width=True,
)

st.markdown(
    """
**Notes**
- Seasonal naive, moving average, ETS, and SARIMA are always attempted.
- Random Forest runs only when training length meets the configured minimum.
- If a simple baseline has the lowest MAE, that is reported without adjustment.
"""
)
