"""Shared Streamlit layout, favicon, and chart defaults."""

from __future__ import annotations

from pathlib import Path

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

ICON = Path(__file__).resolve().parent / "assets" / "favicon.png"

COLORWAY = ["#0B6E6A", "#C4493A", "#D89A04", "#3D5A80", "#6E4B86", "#2F6F4E", "#8C4A32"]

BAND_LABELS = {
    "waiting_0_6": "0–6 months",
    "waiting_6_12": "6–12 months",
    "waiting_12_18": "12–18 months",
    "waiting_18_plus": "18+ months",
}
BAND_COLORS = {
    "0–6 months": "#0B6E6A",
    "6–12 months": "#4C9A96",
    "12–18 months": "#D89A04",
    "18+ months": "#C4493A",
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

_STYLE = """
<style>
div[data-testid="stMetric"] {
    background: rgba(255, 255, 255, 0.82);
    border: 1px solid #D5E3E2;
    border-left: 4px solid #0B6E6A;
    border-radius: 12px;
    padding: 0.55rem 0.85rem 0.35rem 0.85rem;
}
div[data-testid="stMetric"] label {
    color: #3E5554;
}
h1 {
    letter-spacing: -0.03em;
    padding-bottom: 0;
}
</style>
"""

pio.templates["hda"] = go.layout.Template(
    layout=go.Layout(
        colorway=COLORWAY,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Segoe UI, sans-serif", "color": "#142222"},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        margin={"l": 8, "r": 8, "t": 36, "b": 8},
        xaxis={"showgrid": False, "zeroline": False},
        yaxis={"gridcolor": "#E3E8E8", "zeroline": False},
    )
)
pio.templates.default = "hda"


def configure(title: str) -> None:
    """Set the browser title, favicon, and page chrome. Call before any other Streamlit output."""
    st.set_page_config(page_title=title, page_icon=str(ICON), layout="wide")
    st.markdown(_STYLE, unsafe_allow_html=True)
    if ICON.exists() and hasattr(st, "logo"):
        st.logo(str(ICON), icon_image=str(ICON))


def chart(fig: go.Figure, height: int = 420) -> None:
    fig.update_layout(height=height)
    st.plotly_chart(fig, width="stretch")
