"""Promo page: bracket line graph vs baseline"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ui import page_header, render_disclaimer, setup_page

setup_page("Discount Performance Analysis")

BRACKETS = ["0-10%", "10-25%","25-50%", "50%+"]
COLOURS = ['#aae2f1', '#6fbbdb', '#1f5f99','#ff5757']
GREY = '#9f9690'

@st.cache_data
def load_data() -> pd.DataFrame:
    #TODO: replace a real query connection in db.py
    # Must return: dates as the index, coloumns "Baseline" + one per bracket.
    rng = np.random.default_rng(42)
    month = pd.date_range("2024-01-01", periods=24, freq="MS")
    data = {"Baseline": 100 + np.cumsum(rng.normal(0.3, 1, 24))}
    for i, name in enumerate(BRACKETS):
        data[name] = 100 + np.cumsum(rng.normal(0.2 * (i + 1), 1.5, 24))
        df = pd.DataFrame(data, index=month)
        df.index.name = "month"
        return df

df = load_data()

# Sidebar: filters and preferences
with st.sidebar:
    st.header("Filters")
    selected = {n: st.checkbox(n, value=True, key=f"chk_{n}") for n in BRACKETS}
    st.header("Preferences")
    start, end = st.select_slider(
        "Date range", options=list(df.index),
        value=(df.index[0], df.index[-1]),
        format_func=lambda d: d.strftime("%b %Y"),
    )
    show_markers = st.toggle("Show data points", value=False)

df_view = df.loc[start:end]

# Header and chart
page_header("Promotion Percentage against Baseline Sales")

mode = "lines+markers" if show_markers else "lines"
fig = go.Figure()
for name in BRACKETS:  # unselected: grey, drawn first (underneath)
    if not selected[name]:
        fig.add_trace(go.Scatter(
            x=df_view.index, y=df_view[name], mode="lines", name=name,
            line=dict(color=GREY, width=1.5), hoverinfo="skip", showlegend=False))
for name, color in zip(BRACKETS, COLOURS):
    if selected[name]:
        fig.add_trace(go.Scatter(
            x=df_view.index, y=df_view[name], mode=mode, name=name,
            line=dict(color=color, width=2.5)))
fig.add_trace(go.Scatter(
    x=df_view.index, y=df_view["Baseline"], mode=mode, name="Baseline",
    line=dict(color="black", width=3, dash="dash")))
fig.update_layout(height=550, hovermode="x unified",
                  margin=dict(l=10, r=10, t=10, b=10),
                  yaxis_title="Index (baseline start = 100)",
                  legend=dict(orientation="h", y=1.08))
st.plotly_chart(fig, width="stretch")
 
render_disclaimer()