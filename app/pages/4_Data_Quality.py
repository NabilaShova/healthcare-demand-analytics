"""Data quality, provenance, and cleaning decisions."""

from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import streamlit as st
from data_access import DOCS, PROCESSED, REPORTS
from hda_ui import chart, configure

configure("Data Quality")
st.title("Data Quality & Provenance")

dq_json = REPORTS / "data_quality_report.json"
cleaning = DOCS / "cleaning_decisions.md"
provenance = DOCS / "provenance.md"


def _fmt_count(value) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{int(value):,}"


def _coverage_figure(gaps: pd.DataFrame):
    month_numbers = list(range(1, 13))
    month_labels = [pd.Timestamp(2000, month, 1).strftime("%b") for month in month_numbers]
    frame = gaps.copy()
    frame["year"] = frame["month"].dt.year
    frame["month_num"] = frame["month"].dt.month
    frame["present"] = (~frame["is_missing"]).astype(int)
    grid = (
        frame.pivot(index="year", columns="month_num", values="present")
        .reindex(columns=month_numbers)
        .sort_index()
    )
    figure = px.imshow(
        grid,
        x=month_labels,
        color_continuous_scale=["#d62728", "#2ca02c"],
        aspect="auto",
        zmin=0,
        zmax=1,
        labels={"x": "Month", "y": "Year", "color": "Present"},
    )
    figure.update_layout(height=320, coloraxis_showscale=False, margin={"l": 10, "r": 10, "t": 10, "b": 10})
    return figure


if not dq_json.exists():
    st.warning("Quality report missing. Run: python -m src.pipeline")
else:
    report = json.loads(dq_json.read_text(encoding="utf-8"))
    generated = report.get("generated_at_utc")
    if generated:
        st.caption(f"Report generated {generated}")

    waiting = report.get("waiting_list") or {}
    missing_months = waiting.get("missing_months_in_span") or []
    other_issues = []
    for issue in report.get("issues") or []:
        text = str(issue)
        if missing_months and "missing month" in text:
            continue
        other_issues.append(text)

    if missing_months:
        month_label = "month" if len(missing_months) == 1 else "months"
        st.warning(
            "The outpatient national series is missing "
            f"{len(missing_months)} {month_label} inside the published span: "
            + ", ".join(missing_months)
            + "."
        )
    for issue in other_issues:
        st.warning(issue)
    if not missing_months and not other_issues:
        st.success("No data-quality issues recorded.")
    st.subheader("Outpatient waiting-list coverage")
    st.caption(
        " · ".join(
            str(waiting.get(key))
            for key in ("care_type", "grain", "adult_child")
            if waiting.get(key)
        )
    )
    metric_cols = st.columns(4)
    metric_cols[0].metric("Months with data", waiting.get("n_distinct_months", "—"))
    metric_cols[1].metric("Missing months", waiting.get("n_missing_months_in_span", "—"))
    if waiting.get("month_start") and waiting.get("month_end"):
        span = f"{waiting['month_start']} → {waiting['month_end']}"
    else:
        span = "—"
    metric_cols[2].metric("Span", span)
    metric_cols[3].metric("Latest total waiting", _fmt_count(waiting.get("latest_total_waiting")))

    range_cols = st.columns(2)
    range_cols[0].metric("Minimum waiting", _fmt_count(waiting.get("min_total_waiting")))
    range_cols[1].metric("Maximum waiting", _fmt_count(waiting.get("max_total_waiting")))

    gaps_path = PROCESSED / "ntpf_op_month_gaps.csv"
    if gaps_path.exists():
        gaps = pd.read_csv(gaps_path, parse_dates=["month"])
        chart(_coverage_figure(gaps), height=320)
        st.caption("Green months are present. Red months are missing inside the published span. Blank cells are outside the span.")

    missing_months = waiting.get("missing_months_in_span") or []
    if missing_months:
        st.dataframe(
            pd.DataFrame({"Missing month": missing_months}),
            hide_index=True,
            width="stretch",
        )

    st.subheader("Annual activity tables")
    activity_rows = []
    for name, info in (report.get("activity") or {}).items():
        if not isinstance(info, dict):
            continue
        years = info.get("years") or []
        activity_rows.append(
            {
                "Table": str(name).upper(),
                "Rows loaded": info.get("rows"),
                "First year": min(years) if years else None,
                "Last year": max(years) if years else None,
                "Years": len(years),
                "Series-break rows": info.get("n_break_flag_rows"),
            }
        )
    if activity_rows:
        activity = pd.DataFrame(activity_rows)
        table_col, chart_col = st.columns([1.15, 1])
        with table_col:
            st.dataframe(activity, hide_index=True, width="stretch")
        with chart_col:
            activity_chart = px.bar(
                activity,
                x="Table",
                y="Rows loaded",
                text="Rows loaded",
            )
            activity_chart.update_traces(textposition="outside")
            activity_chart.update_layout(height=360, margin={"l": 10, "r": 10, "t": 30, "b": 10})
            chart(activity_chart, height=360)
    else:
        st.info("No activity-table summary in the quality report.")

    st.subheader("Ingested files")
    sources = pd.DataFrame(report.get("sources") or [])
    if sources.empty:
        st.info("No ingest records in the quality report.")
    else:
        def _source_label(row: pd.Series) -> str:
            table_code = row.get("table_code")
            if pd.notna(table_code) and str(table_code).strip():
                return str(table_code)
            url = row.get("url") or ""
            name = url.rstrip("/").split("/")[-1] if url else ""
            return name or str(row.get("source") or "source")

        sources["file"] = sources.apply(_source_label, axis=1)
        sources["size_kb"] = pd.to_numeric(sources["bytes"], errors="coerce") / 1024
        sources["dataset"] = sources.apply(
            lambda row: row.get("care_type") or row.get("table_code") or row.get("source"),
            axis=1,
        )
        size_chart = px.bar(
            sources,
            x="size_kb",
            y="file",
            color="source",
            orientation="h",
            labels={"size_kb": "Size (KB)", "file": "File", "source": "Source"},
            hover_data={"year": True, "dataset": True, "size_kb": ":.1f"},
        )
        size_chart.update_layout(
            height=520,
            yaxis={"categoryorder": "total ascending"},
            margin={"l": 10, "r": 10, "t": 30, "b": 10},
        )
        chart(size_chart, height=520)

        source_table = pd.DataFrame(
            {
                "Source": sources["source"],
                "Dataset": sources["dataset"],
                "Year": pd.to_numeric(sources["year"], errors="coerce").astype("Int64"),
                "Size (KB)": sources["size_kb"].round(1),
                "Retrieved (UTC)": sources["retrieved_at_utc"],
                "Attribution": sources["attribution"],
                "Licence": sources["licence"],
                "URL": sources["url"],
                "SHA-256": sources["sha256"],
            }
        )
        st.dataframe(
            source_table,
            hide_index=True,
            width="stretch",
            column_config={
                "URL": st.column_config.LinkColumn("URL"),
                "Year": st.column_config.NumberColumn("Year", format="%d"),
                "Size (KB)": st.column_config.NumberColumn("Size (KB)", format="%.1f"),
            },
        )

    forecast = report.get("forecast") or {}
    if forecast:
        st.subheader("Forecast artefacts")
        forecast_cols = st.columns(3)
        forecast_cols[0].metric("Metric rows", forecast.get("rows", "—"))
        forecast_cols[1].metric("Models", len(forecast.get("models") or []))
        forecast_cols[2].metric("Splits", ", ".join(forecast.get("splits") or []) or "—")
        models = forecast.get("models") or []
        if models:
            st.dataframe(pd.DataFrame({"Model": models}), hide_index=True, width="stretch")

if cleaning.exists():
    st.subheader("Cleaning decisions")
    st.markdown(cleaning.read_text(encoding="utf-8"))

if provenance.exists():
    st.subheader("Provenance")
    st.markdown(provenance.read_text(encoding="utf-8"))
