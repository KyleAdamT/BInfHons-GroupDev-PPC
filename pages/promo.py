"""Promotions page: total sales over time by discount bracket, vs a no-discount baseline."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
 
from db import PPC_TRANSACTIONS
from ui import page_header, render_disclaimer, setup_page
 
setup_page("Promotions")
#TODO: call page_header, idk where 
# ---------- Settings the team / client may want to change ----------
STEP = 10  # bracket width in percentage points (use a number that divides 100: 5, 10, 20, 25)
DISCOUNT_IS_FRACTION = False  # True if the discount column stores 0.15 for 15%, False if it stores 15
GREY = "#cfcfcf"
PALETTE = ["#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A",
           "#19D3F3", "#FF6692", "#B6E880", "#FF97FF", "#FECB52"]
FREQS = {"Day": "D", "Week": "W", "Month": "MS"}   # label shown -> pandas code
 
 
# The three arguments are part of the cache key, so changing any of them
# (or the settings above, which are passed in below) never shows stale data.
@st.cache_data(ttl="5m")
def load_data(freq: str, step: int, is_fraction: bool) -> pd.DataFrame:
    """Total sales per period. Rows = periods, columns = Baseline + discount brackets."""
    rows = PPC_TRANSACTIONS.data
    if not rows:
        return pd.DataFrame()
 
    df = pd.DataFrame(rows)
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True).dt.tz_localize(None)
    df["value"] = pd.to_numeric(df["value"])
    discount = pd.to_numeric(df["discount"])
    pct = discount * 100 if is_fraction else discount
 
    # Baseline = exactly 0% discount. Brackets are (0,10], (10,20], ... so a
    # discount of exactly 10% falls in the lower bracket ("0–10%").
    edges = [-0.001, 0] + list(range(step, 101, step))
    labels = ["Baseline"] + [f"{lo}–{lo + step}%" for lo in range(0, 100, step)]
    df["bracket"] = pd.cut(pct, bins=edges, labels=labels)
 
    totals = (
        df.groupby([pd.Grouper(key="datetime", freq=freq), "bracket"], observed=True)["value"]
        .sum()
        .unstack("bracket")
    )
    # Periods with no sales at all count as 0 instead of being skipped
    all_periods = pd.date_range(totals.index.min(), totals.index.max(), freq=freq)
    totals = totals.reindex(all_periods).fillna(0)
    totals = totals[[c for c in labels if c in totals.columns]]  # hides brackets with no sales
    totals.index.name = "period"
    return totals
 
 
# ---------- Sidebar: reserve the Filters spot first, then Preferences ----------
with st.sidebar:
    filters_box = st.container()   # filled in later, once the data is loaded
    st.header("Preferences")
    freq_name = st.selectbox("Group sales by", list(FREQS), index=2)
    scale = st.radio("Show as", ["Total sales", "% of baseline"])
    show_markers = st.toggle("Show data points", value=False)
 
df = load_data(FREQS[freq_name], STEP, DISCOUNT_IS_FRACTION)
 
# ---------- Header ----------
page_header("Promotions: sales by discount bracket")
 
if df.empty or "Baseline" not in df.columns or len(df) < 2:
    st.warning("Not enough transaction data to draw the chart yet.")
    st.stop()
 
if len(PPC_TRANSACTIONS.data) >= 1000:
    st.warning("1000 or more transactions were loaded. The database may be cutting results "
               "off, so these totals could be incomplete. Ask whoever owns db.py about this.")
 
# ---------- Sidebar: filters ----------
brackets = [c for c in df.columns if c != "Baseline"]
colours = {b: PALETTE[i % len(PALETTE)] for i, b in enumerate(brackets)}
 
with filters_box:
    st.header("Filters")
    dmin, dmax = df.index.min().to_pydatetime(), df.index.max().to_pydatetime()
    start, end = st.slider(
        "Date range", min_value=dmin, max_value=dmax, value=(dmin, dmax),
        format="MMM YYYY" if freq_name == "Month" else "D MMM YYYY",
    )
    st.subheader("Discount brackets")
    selected = {b: st.checkbox(b, value=True, key=f"chk_{b}") for b in brackets}
 
df_view = df.loc[start:end]
if scale == "% of baseline":
    base = df_view["Baseline"].replace(0, np.nan)   # avoid dividing by 0
    df_view = df_view.div(base, axis=0) * 100
    y_title = "Sales as % of baseline sales"
else:
    y_title = "Total sales"
 
# ---------- Chart ----------
if not any(selected.values()):
    st.info("Tick at least one discount bracket in the left panel to compare it with the baseline.")
 
mode = "lines+markers" if show_markers else "lines"
fig = go.Figure()
for b in brackets:  # unselected: thin grey line, drawn first so it sits underneath
    if not selected[b]:
        fig.add_trace(go.Scatter(
            x=df_view.index, y=df_view[b], mode="lines", name=b,
            line=dict(color=GREY, width=1.5), hoverinfo="skip", showlegend=False))
for b in brackets:  # selected: coloured, same colour every time
    if selected[b]:
        fig.add_trace(go.Scatter(
            x=df_view.index, y=df_view[b], mode=mode, name=b,
            line=dict(color=colours[b], width=2.5)))
fig.add_trace(go.Scatter(  # baseline is always shown
    x=df_view.index, y=df_view["Baseline"], mode=mode, name="Baseline (no discount)",
    line=dict(color="black", width=3, dash="dash")))
fig.update_layout(height=550, hovermode="x unified",
                  margin=dict(l=10, r=10, t=10, b=10),
                  xaxis_title="Time", yaxis_title=y_title,
                  legend=dict(orientation="h", y=1.08))
st.plotly_chart(fig, width="stretch")
 
render_disclaimer()
 
