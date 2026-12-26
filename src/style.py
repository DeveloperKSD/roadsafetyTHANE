"""Dashboard styling: header, metric cards and map legend."""
import plotly.graph_objects as go
import streamlit as st

from src.visualisation import COLOURS

CSS = """<style>
.block-container {padding-top: 3.5rem; padding-bottom: 2rem; max-width: 1350px;}
h1, h2, h3 {letter-spacing: -.01em;}
h3 {font-size: 1.15rem !important;}
.sr-head {border-left: 6px solid #f2b705; background: #17252a; color: #fff;
          padding: 14px 20px; border-radius: 6px; margin-bottom: 6px;}
.sr-head b {font-size: 1.6rem;} .sr-head div {color: #c5d3d6; font-size: .92rem;}
[data-testid="stMetric"] {background: #f6f9f9; border-color: #dbe5e7;}
.sr-key {display: inline-block; margin-right: 18px; font-size: .85rem;}
.sr-key i {display: inline-block; width: 22px; height: 5px; margin-right: 6px; vertical-align: middle;}
footer, [data-testid="stDecoration"] {display: none;}
</style>"""


def header() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="sr-head"><b>SafeRoute Thane</b><div>Road inspection priorities for '
                'pedestrians and two-wheeler riders</div></div>', unsafe_allow_html=True)


def legend() -> None:
    labels = {"High": "High (top 10%)", "Medium": "Medium (next 20%)", "Lower": "Lower",
              "Not assessed": "Bridge, not scored"}
    st.markdown("".join(f'<span class="sr-key"><i style="background:{COLOURS[k]}"></i>{v}</span>'
                        for k, v in labels.items()), unsafe_allow_html=True)


def tidy(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(height=height, margin={"l": 0, "r": 10, "t": 8, "b": 0},
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig
