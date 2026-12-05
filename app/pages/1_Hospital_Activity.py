"""Hospital activity — descriptive / diagnostic only."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st
from data_access import load_table
from hda_ui import chart, configure

configure("Hospital Activity")
st.title("Hospital Activity")
st.caption("Annual JQ12, KTA30, and HIPE series. These charts describe the hospital system. They are not forecast inputs.")

jq = load_table("jq12_hospital_activities.parquet", "jq12_hospital_activities.csv")
kta = load_table("kta30_summary.parquet", "kta30_summary.csv")
hipe03 = load_table("hipe03_activity.parquet", "hipe03_activity.csv")
hipe06 = load_table("hipe06_activity.parquet", "hipe06_activity.csv")

jq_tab, kta_tab, hipe_tab, sql_tab = st.tabs(["JQ12", "KTA30", "HIPE", "SQL diagnostics"])

with jq_tab:
    if jq is None or jq.empty:
        st.warning("JQ12 processed file missing.")
    else:
        discharges = jq[jq["measure"] == "DISCHARGES"].sort_values("year")
        bed_days = jq[jq["measure"] == "BEDDAYTOT"].sort_values("year")
        stay = jq[jq["measure"] == "ALOSTOT"].sort_values("year")
        occupancy = jq[jq["measure"] == "OCCRTTOT"].sort_values("year")
        cards = st.columns(4)
        if not discharges.empty:
            cards[0].metric("Latest inpatient discharges", f"{discharges.iloc[-1]['value']:,.0f}", str(int(discharges.iloc[-1]["year"])))
        if not bed_days.empty:
            cards[1].metric("Latest curative bed-days", f"{bed_days.iloc[-1]['value']:,.0f}", str(int(bed_days.iloc[-1]["year"])))
        if not stay.empty:
            cards[2].metric("Latest total-care length of stay", f"{stay.iloc[-1]['value']:.2f}", "days")
        if not occupancy.empty:
            cards[3].metric("Latest total-care occupancy", f"{occupancy.iloc[-1]['value']:.1f}%")

        left, right = st.columns(2)
        with left:
            st.subheader("Inpatient discharges")
            discharge_chart = px.line(discharges, x="year", y="value", markers=True, labels={"year": "Year", "value": "Discharges"})
            for year in sorted(discharges.loc[discharges["break_flag"].fillna(False), "year"].unique()):
                discharge_chart.add_vline(x=year, line_dash="dot", line_color="#C4493A")
            chart(discharge_chart, height=360)
        with right:
            st.subheader("Curative bed-days")
            chart(
                px.line(bed_days, x="year", y="value", markers=True, labels={"year": "Year", "value": "Bed-days"}),
                height=360,
            )

        care_split = jq[jq["measure"].isin(["DISCHSOM", "DISCHPSY"])].copy()
        occ_split = jq[jq["measure"].isin(["OCCRTSOM", "OCCRTPSY", "OCCRTTOT"])].copy()
        split_left, split_right = st.columns(2)
        with split_left:
            st.subheader("Somatic and psychiatric discharges")
            chart(
                px.line(
                    care_split,
                    x="year",
                    y="value",
                    color="measure_label",
                    markers=True,
                    labels={"year": "Year", "value": "Discharges", "measure_label": "Series"},
                ),
                height=360,
            )
        with split_right:
            st.subheader("Occupancy")
            chart(
                px.line(
                    occ_split,
                    x="year",
                    y="value",
                    color="measure_label",
                    markers=True,
                    labels={"year": "Year", "value": "Occupancy (%)", "measure_label": "Series"},
                ),
                height=360,
            )
        st.caption("A dotted line marks a JQ12 series-break flag, including the 2020 private-hospital inclusion.")

with kta_tab:
    if kta is None or kta.empty:
        st.warning("KTA30 processed file missing.")
    else:
        volume_labels = [
            "Number of  inpatient discharges",
            "Number of inpatient discharges",
            "Surgical inpatients",
            "Daycases",
            "Inpatients and Daycases",
            "Emergency attendances",
            "Outpatient attendances",
        ]
        bed_day_labels = ["Total inpatient bed-days used"]
        capacity_labels = ["Number of acute inpatient beds", "Daycase beds"]
        rate_labels = [
            "Percentage of inpatient bed-days used by patients aged 65 years and over",
            "Percentage of day cases in patients aged 65 years and over",
            "Day cases as a percentage of total discharges",
        ]
        stay_labels = ["Average length of stay for inpatients"]

        def _series(labels: list[str]) -> pd.DataFrame:
            return kta[kta["measure_label"].isin(labels)].sort_values("year")

        st.subheader("Activity volumes")
        chart(
            px.line(
                _series(volume_labels),
                x="year",
                y="value",
                color="measure_label",
                markers=True,
                labels={"year": "Year", "value": "Count", "measure_label": "Indicator"},
            ),
            height=420,
        )
        st.subheader("Inpatient bed-days")
        chart(
            px.line(
                _series(bed_day_labels),
                x="year",
                y="value",
                markers=True,
                labels={"year": "Year", "value": "Bed-days"},
            ),
            height=320,
        )
        cap_col, rate_col = st.columns(2)
        with cap_col:
            st.subheader("Bed capacity")
            chart(
                px.line(
                    _series(capacity_labels),
                    x="year",
                    y="value",
                    color="measure_label",
                    markers=True,
                    labels={"year": "Year", "value": "Beds", "measure_label": "Indicator"},
                ),
                height=360,
            )
        with rate_col:
            st.subheader("Shares")
            chart(
                px.line(
                    _series(rate_labels),
                    x="year",
                    y="value",
                    color="measure_label",
                    markers=True,
                    labels={"year": "Year", "value": "Percent", "measure_label": "Indicator"},
                ),
                height=360,
            )
        st.subheader("Average length of stay")
        chart(
            px.line(
                _series(stay_labels),
                x="year",
                y="value",
                markers=True,
                labels={"year": "Year", "value": "Days"},
            ),
            height=320,
        )

with hipe_tab:
    if hipe03 is None and hipe06 is None:
        st.warning("HIPE processed files missing.")
    if hipe03 is not None and not hipe03.empty:
        st.subheader("HIPE03 discharges by care segment")
        hipe_segments = hipe03[hipe03["segment"].isin(["Inpatient", "Daycases"])].sort_values("year")
        chart(
            px.bar(
                hipe_segments,
                x="year",
                y="value",
                color="segment",
                barmode="group",
                labels={"year": "Year", "value": "Discharges", "segment": "Segment"},
            ),
            height=400,
        )
    if hipe06 is not None and not hipe06.empty:
        st.subheader("HIPE06 inpatient activity")
        for label, frame in hipe06.groupby("measure_label"):
            st.markdown(f"**{label}**")
            chart(
                px.line(
                    frame.sort_values("year"),
                    x="year",
                    y="value",
                    markers=True,
                    labels={"year": "Year", "value": label},
                ),
                height=280,
            )

def _activity_diagnostics(
    jq_frame: pd.DataFrame | None,
    kta_frame: pd.DataFrame | None,
    hipe_frame: pd.DataFrame | None,
) -> pd.DataFrame:
    """Same yearly join as sql/analysis/020_activity_diagnostics.sql, from the local tables."""
    frames: list[pd.DataFrame] = []
    if jq_frame is not None and not jq_frame.empty:
        discharges = jq_frame.loc[
            (jq_frame["source_table"] == "JQ12") & (jq_frame["measure"] == "DISCHARGES"),
            ["year", "value", "break_flag"],
        ].rename(columns={"value": "inpatient_discharges", "break_flag": "jq12_break_flag"})
        frames.append(discharges)
    if kta_frame is not None and not kta_frame.empty:
        bed_days = kta_frame.loc[
            kta_frame["measure_label"].str.contains("Total inpatient bed-days used", case=False, na=False),
            ["year", "value"],
        ].rename(columns={"value": "kta30_bed_days"})
        frames.append(bed_days)
    if hipe_frame is not None and not hipe_frame.empty:
        hipe_days = hipe_frame.loc[
            hipe_frame["measure_label"].str.contains("Number of bed days", case=False, na=False),
            ["year", "value"],
        ].rename(columns={"value": "hipe_bed_days"})
        frames.append(hipe_days)
    if not frames:
        return pd.DataFrame()
    combined = frames[0]
    for frame in frames[1:]:
        combined = combined.merge(frame, on="year", how="outer")
    combined = combined.sort_values("year")
    if "inpatient_discharges" in combined.columns:
        combined["prev_discharges"] = combined["inpatient_discharges"].shift(1)
        combined["yoy_discharge_change"] = combined["inpatient_discharges"] - combined["prev_discharges"]
    return combined.reset_index(drop=True)


with sql_tab:
    st.subheader("Activity diagnostics")
    st.caption("Inpatient discharges, bed-days, and the year-to-year change in discharges.")
    diagnostics = _activity_diagnostics(jq, kta, hipe06)
    if diagnostics.empty:
        st.warning("Activity diagnostics are unavailable until the annual tables are loaded.")
    else:
        change = px.bar(
            diagnostics.dropna(subset=["yoy_discharge_change"]) if "yoy_discharge_change" in diagnostics.columns else diagnostics,
            x="year",
            y="yoy_discharge_change",
            labels={"year": "Year", "yoy_discharge_change": "Change in discharges"},
        )
        chart(change, height=320)
        st.dataframe(diagnostics, hide_index=True, width="stretch")
