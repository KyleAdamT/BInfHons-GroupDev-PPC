"""pages/promo.py

Promotions page: total sales over time by discount bracket, vs a no-discount baseline.
Uses the shared sidebar filter and time helpers from ui.py."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
 
from db import fetch_transactions, get_transaction_date_bounds
from ui import (
    TZ,
    X_TITLE,
    all_periods_in_range,
    page_header, 
    period_start,
    render_disclaimer, 
    setup_page,
    sidebar_date_filter,
    local_range_to_utc,
)
 
setup_page("Promotion Analysis")
page_header("Promotion Analysis")


# ---------- Settings the team / client may want to change ----------
STEP = 10  # bracket width in percentage points (use a number that divides 100: 5, 10, 20, 25)
DISCOUNT_IS_FRACTION = False  # True if the discount column stores 0.15 for 15%, False if it stores 15
GREY = "#cfcfcf"
PALETTE = ["#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A",
           "#19D3F3", "#FF6692", "#B6E880", "#FF97FF", "#FECB52"]

def bracket_scheme(step: int):
    """Bin edges and labels. Baseline = exactly 0% discount. Brackets are (0,10], (10,20], ... so a discount of exactly 10% falls in "0-10%"."""
    edges = [-0.001,0] + list(range(step, 101, step))
    labels =["Baseline"] + [f"{lo}-{lo + step}%" for lo in range(0, 100, step)]
    return edges, labels
 
 
def load_data(rows: list[dict], step: int, is_fraction: bool) -> pd.DataFrame:
    # check if there are any transactions, if not return an empty dataframe with appropriate columns
    if not rows:
        return pd.DataFrame(columns=["datetime", "value", "discount", "bracket"])
    df = pd.DataFrame(rows, columns=["datetime", "value", "discount"])
    df["datetime"] = (
        pd.to_datetime(df["datetime"], utc=True)
        .dt.tz_convert(TZ)
        .dt.tz_localize(None)
    )
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    discount = pd.to_numeric(df["discount"], errors="coerce")
    pct = discount * 100 if is_fraction else discount

    edges, labels = bracket_scheme(step)
    df["bracket"] = pd.cut(pct, bins=edges, labels=labels)
    return df.dropna(subset=["datetime", "value", "bracket"])


DATA_MIN, DATA_MAX = get_transaction_date_bounds()
if DATA_MIN is None or DATA_MAX is None:
    st.warning("No transactions found for this pharmacy selection.")
    st.stop()

range_start, range_end, view_by = sidebar_date_filter(
    DATA_MIN,
    DATA_MAX,
    default_days=365,
    show_view_by=True
)

# get the transaction data in UTC for the selected date range, convert to local time
start_utc, end_utc = local_range_to_utc(range_start, range_end)
transaction_rows = fetch_transactions(
    "datetime,value,discount",
    start_utc=start_utc,
    end_utc=end_utc,
)
df = load_data(transaction_rows, STEP, DISCOUNT_IS_FRACTION)

if df.empty:
    st.warning("Not enough transaction data in this date range to draw the chart yet.")
    st.stop()

# FILTER (sidebar filter from ui.py)

in_range = df[(df["datetime"] >= range_start) & (df["datetime"] < range_end)].copy()
if in_range.empty:
    st.warning("No transactions in this date range.")
    st.stop()

# TOTAL SALES PER PERIOD (rows = periods, columns = Baseline + discount brackets)

in_range['period'] = period_start(in_range["datetime"], view_by)
all_periods = all_periods_in_range(range_start, range_end, view_by)

_, all_labels = bracket_scheme(STEP)
totals = (
    in_range.groupby(["period", "bracket"], observed=True)["value"].sum().unstack("bracket")
)
totals.columns = totals.columns.astype(str)
totals = totals.reindex(all_periods).fillna(0)       #periods with no sales count as 0
totals = totals[[c for c in all_labels if c in totals.columns]]      #hides brackets with no sales
if "Baseline" not in totals.columns:
    totals.insert(0, "Baseline", 0.0)

brackets = [c for c in totals.columns if c != "Baseline"]
colours = {b: PALETTE[i % len(PALETTE)] for i, b in enumerate(brackets)}

# SIDEBAR: bracket checkboxes + preferences (below the shared date filter)
 
with st.sidebar:
    st.subheader("Discount brackets")
    selected = {b: st.checkbox(b, value=True, key=f"chk_{b}") for b in brackets}
 
    st.subheader("Preferences")
    scale = st.radio("Show as", ["Total sales", "% of baseline"])
    show_markers = st.toggle("Show data points", value=False)
 
df_view = totals
if scale == "% of baseline":
    base = df_view["Baseline"].replace(0, np.nan)   # avoid dividing by 0
    df_view = df_view.div(base, axis=0) * 100
    y_title = "Sales as % of baseline sales"
else:
    y_title = "Total sales"
 
 
# CHART
 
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
                  xaxis_title=X_TITLE[view_by], yaxis_title=y_title,
                  legend=dict(orientation="h", y=1.08))
st.plotly_chart(fig, width="stretch")
 
render_disclaimer()