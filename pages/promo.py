"""Promotions page: total sales over time by discount bracket."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from db import fetch_promotion_summary, get_transaction_date_bounds
from ui import (
    CHART_PALETTE,
    GREY_01,
    X_TITLE,
    all_periods_in_range,
    local_range_to_utc,
    page_header,
    render_disclaimer,
    setup_page,
    sidebar_date_filter,
)

setup_page("Promotion Analysis")
page_header("Promotion Analysis")

STEP = 10
DISCOUNT_IS_FRACTION = False


def bracket_scheme(step: int) -> tuple[list[float], list[str]]:
    edges = [-0.001, 0] + list(range(step, 101, step))
    labels = ["Baseline"] + [f"{lo}-{lo + step}%" for lo in range(0, 100, step)]
    return edges, labels


DATA_MIN, DATA_MAX = get_transaction_date_bounds()
if DATA_MIN is None or DATA_MAX is None:
    st.warning("No transactions found for this pharmacy selection.")
    st.stop()

range_start, range_end, view_by = sidebar_date_filter(
    DATA_MIN,
    DATA_MAX,
    default_days=365,
    show_view_by=True,
)

start_utc, end_utc = local_range_to_utc(range_start, range_end)
summary_rows = fetch_promotion_summary(
    start_utc,
    end_utc,
    view_by,
    STEP,
    DISCOUNT_IS_FRACTION,
)
if not summary_rows:
    st.warning("Not enough transaction data in this date range to draw the chart yet.")
    st.stop()

summary = pd.DataFrame(summary_rows)
summary["period_start"] = pd.to_datetime(summary["period_start"])
summary["total_sales"] = pd.to_numeric(summary["total_sales"], errors="raise")
all_periods = all_periods_in_range(range_start, range_end, view_by)

_, all_labels = bracket_scheme(STEP)
totals = (
    summary.pivot(
        index="period_start",
        columns="bracket",
        values="total_sales",
    )
    .reindex(all_periods)
    .fillna(0)
)
totals = totals[[label for label in all_labels if label in totals.columns]]
if "Baseline" not in totals.columns:
    totals.insert(0, "Baseline", 0.0)

brackets = [label for label in totals.columns if label != "Baseline"]
colours = {
    bracket: CHART_PALETTE[index % len(CHART_PALETTE)]
    for index, bracket in enumerate(brackets)
}

with st.sidebar:
    st.subheader("Preferences")
    scale = st.radio("Show as", ["Total sales", "% of baseline"])
    show_markers = st.toggle("Show data points", value=False)

selected = st.pills(
    "Highlight brackets (the others turn grey)",
    brackets,
    selection_mode="multi",
    default=brackets,
) or []

if scale == "% of baseline":
    baseline = totals["Baseline"].replace(0, np.nan)
    chart_data = totals.div(baseline, axis=0) * 100
    y_title = "Sales as % of baseline sales"
else:
    chart_data = totals
    y_title = "Total sales"

if not selected:
    st.info("Select at least one discount bracket to compare it with the baseline.")

mode = "lines+markers" if show_markers else "lines"
fig = go.Figure()
for bracket in brackets:
    is_selected = bracket in selected
    fig.add_trace(
        go.Scatter(
            x=chart_data.index,
            y=chart_data[bracket],
            mode=mode,
            name=bracket,
            line=dict(
                color=colours[bracket] if is_selected else GREY_01,
                width=2.5 if is_selected else 1.5,
            ),
        )
    )

fig.add_trace(
    go.Scatter(
        x=chart_data.index,
        y=chart_data["Baseline"],
        mode=mode,
        name="Baseline (no discount)",
        line=dict(color="black", width=3, dash="dash"),
    )
)
fig.update_layout(
    height=550,
    hovermode="x unified",
    margin=dict(l=10, r=10, t=10, b=10),
    xaxis_title=X_TITLE[view_by],
    yaxis_title=y_title,
    legend=dict(orientation="h", y=1.08),
)
st.plotly_chart(fig, width="stretch")

render_disclaimer()
