"""Shared Streamlit layout, favicon, and chart defaults."""

from __future__ import annotations

from pathlib import Path

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

ICON = Path(__file__).resolve().parent / "assets" / "favicon.png"

ACCENT = "#0f766e"
TEXT = "#1f2328"
MUTED = "#656d76"
LINE = "#d0d7de"
PANEL = "#f6f8fa"

COLORWAY = ["#0f766e", "#94a3b8", "#c4493a", "#d89a04", "#475569", "#4c9a96", "#2563eb"]

BAND_LABELS = {
    "waiting_0_6": "0–6 months",
    "waiting_6_12": "6–12 months",
    "waiting_12_18": "12–18 months",
    "waiting_18_plus": "18+ months",
}
BAND_COLORS = {
    "0–6 months": "#0f766e",
    "6–12 months": "#4c9a96",
    "12–18 months": "#d89a04",
    "18+ months": "#c4493a",
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

_STYLE = """
<style>
html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    background: #f6f8fa;
}
div[data-testid="stMainBlockContainer"].block-container {
    padding-top: 4.8rem;
}
section[data-testid="stSidebar"] {
    background: #f6f8fa;
    border-right: 1px solid #d0d7de;
}
h1, h2, h3 {
    color: #1f2328;
    font-weight: 650;
    letter-spacing: -0.02em;
}
h1 { font-size: 1.55rem; padding-bottom: 0; }
[data-testid="stCaptionContainer"] { color: #656d76; }
div[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #d0d7de;
    border-radius: 10px;
    padding: 0.7rem 0.9rem 0.45rem 0.9rem;
}
div[data-testid="stMetric"]::before {
    content: "";
    display: block;
    width: 28px;
    height: 4px;
    border-radius: 2px;
    background: #0f766e;
    margin-bottom: 0.45rem;
}
div[data-testid="stHorizontalBlock"] > div:nth-child(2) div[data-testid="stMetric"]::before { background: #475569; }
div[data-testid="stHorizontalBlock"] > div:nth-child(3) div[data-testid="stMetric"]::before { background: #c4493a; }
div[data-testid="stMetricValue"] { color: #1f2328; font-size: 1.35rem; }
div[data-testid="stMetricLabel"] { color: #656d76; }
div[data-testid="stPlotlyChart"],
div[data-testid="stDataFrame"] {
    background: #ffffff;
    border: 1px solid #d0d7de;
    border-radius: 10px;
    padding: 0.35rem 0.45rem 0.15rem 0.45rem;
}
div[data-testid="stTabs"] button[aria-selected="true"] { color: #0f766e; }
</style>
"""

pio.templates["hda"] = go.layout.Template(
    layout=go.Layout(
        colorway=COLORWAY,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Segoe UI, Helvetica, Arial, sans-serif", "color": TEXT, "size": 12},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        margin={"l": 8, "r": 8, "t": 28, "b": 8},
        xaxis={"showgrid": False, "zeroline": False, "color": MUTED},
        yaxis={"gridcolor": LINE, "zeroline": False, "color": MUTED},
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
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Segoe UI, Helvetica, Arial, sans-serif", "color": TEXT, "size": 12},
    )
    fig.update_xaxes(showgrid=False, zeroline=False, color=MUTED)
    fig.update_yaxes(gridcolor=LINE, zeroline=False, color=MUTED)
    st.plotly_chart(fig, width="stretch")
