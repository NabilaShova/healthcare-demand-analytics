"""Data quality, provenance, and cleaning decisions."""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"
DOCS = ROOT / "docs"

st.set_page_config(page_title="Data Quality", layout="wide")
st.title("Data Quality & Provenance")

dq_json = REPORTS / "data_quality_report.json"
dq_md = REPORTS / "data_quality_report.md"
cleaning = DOCS / "cleaning_decisions.md"
provenance = DOCS / "provenance.md"

if dq_json.exists():
    st.subheader("Machine-readable quality report")
    st.json(json.loads(dq_json.read_text(encoding="utf-8")))
else:
    st.warning("Quality report missing.")

if dq_md.exists():
    st.subheader("Quality report (markdown)")
    st.markdown(dq_md.read_text(encoding="utf-8"))

if cleaning.exists():
    st.subheader("Cleaning decisions")
    st.markdown(cleaning.read_text(encoding="utf-8"))

if provenance.exists():
    st.subheader("Provenance")
    st.markdown(provenance.read_text(encoding="utf-8"))
