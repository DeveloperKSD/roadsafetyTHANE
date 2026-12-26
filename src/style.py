"""Global dashboard styling: theme CSS, page header, map legend and chart defaults."""
import plotly.graph_objects as go
import streamlit as st

from src.visualisation import COLOURS

CSS = """<style>
.block-container {padding: 3.5rem 2rem 2.5rem; max-width: 1360px;}
h1, h2, h3 {color: #17252A; letter-spacing: -.01em;}
.block-container h2 {font-size: 1.7rem; font-weight: 700;}
.block-container h3 {font-size: 1.25rem; font-weight: 600;}
.sr-head {background: #17252A; border-left: 6px solid #F2B705; border-radius: 8px; padding: 16px 22px;}
.sr-head b {color: #fff; font-size: 1.75rem; line-height: 1.25;}
.sr-head div {color: #C9D8DB; font-size: .95rem;}
.sr-brand {font-size: 1.3rem; font-weight: 700; padding-bottom: 10px; border-bottom: 3px solid #F2B705;}
[data-testid="stSidebar"] [role="radiogroup"] {gap: 4px; width: 100%;}
[data-testid="stSidebar"] [role="radiogroup"] label {width: 100%; margin: 0; padding: 7px 10px; border-radius: 6px;}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {background: #22363D;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background: #0B6E69; font-weight: 600;}
[data-testid="stMetric"] {background: #fff; border: 1px solid #D5DFE2; border-top: 4px solid #0B6E69;
    border-radius: 8px; padding: 14px 18px; height: 100%;}
[data-testid="stMetricValue"] {font-size: 2rem; font-weight: 700; font-variant-numeric: tabular-nums;}
[data-testid="stMetricLabel"] p {font-size: .9rem; font-weight: 500;}
[data-testid="stDataFrame"], [data-testid="stPlotlyChart"], [data-testid="stExpander"] details {
    background: #fff; border-radius: 8px;}
[data-testid="stPlotlyChart"] {border: 1px solid #D5DFE2; padding: 8px; box-sizing: border-box;}
.stButton button, .stDownloadButton button {font-weight: 600; border: 1px solid #0B6E69; color: #0B6E69;}
.stButton button:hover, .stDownloadButton button:hover {background: #0B6E69; color: #fff;}
button:focus-visible, a:focus-visible {outline: 3px solid #F2B705; outline-offset: 2px;}
.sr-note {background: #FFF7DC; border: 1px solid #F2B705; border-radius: 8px; padding: 10px 16px;}
.st-key-user {background: #fff; border: 2px solid #0B6E69; border-radius: 8px; padding: 10px 16px;}
.st-key-user label p {font-weight: 600; font-size: 1rem;}
.sr-legend {background: #fff; border: 1px solid #D5DFE2; border-radius: 8px; padding: 8px 14px;}
.sr-key {display: inline-block; margin-right: 18px; font-size: .9rem;}
.sr-key i {display: inline-block; width: 22px; height: 6px; margin-right: 6px; vertical-align: middle;}
footer, [data-testid="stDecoration"] {display: none;}
@media (max-width: 1100px) {
  [data-testid="stHorizontalBlock"] {flex-wrap: wrap;}
  [data-testid="stColumn"] {min-width: min(100%, 320px);}
}
[data-testid="stSidebar"] [data-testid="stExpander"] details {background: #22363D;}
.sr-head {margin-bottom: 6px;}
.sr-note {margin-bottom: 4px;}
[data-testid="stSidebar"] .stButton button {color: #F2B705; border-color: #F2B705;}
[data-testid="stSidebar"] .stButton button:hover {background: #F2B705; color: #17252A;}
</style>"""


def header() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="sr-head"><b>SafeRoute Thane</b>'
                '<div>Road Safety Inspection Intelligence</div></div>', unsafe_allow_html=True)


def disclaimer() -> None:
    st.markdown('<div class="sr-note"><b>Preliminary infrastructure screening — not accident prediction.</b> '
                'Scores are not validated accident probabilities.</div>', unsafe_allow_html=True)


def brand() -> None:
    st.sidebar.markdown('<div class="sr-brand">SafeRoute</div>', unsafe_allow_html=True)


def legend() -> None:
    labels = {"High": "High (top 10%)", "Medium": "Medium (next 20%)", "Lower": "Lower",
              "Not assessed": "Not assessed (bridge, dashed)"}
    keys = "".join(f'<span class="sr-key"><i style="background:{COLOURS[k]}"></i>{v}</span>'
                   for k, v in labels.items())
    st.markdown(f'<div class="sr-legend">{keys}</div>', unsafe_allow_html=True)


def tidy(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(height=height, margin={"l": 8, "r": 16, "t": 12, "b": 8},
                      font={"family": "Inter, sans-serif", "size": 14, "color": "#17252A"},
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(gridcolor="#E4EDEE")
    fig.update_yaxes(automargin=True)
    return fig
