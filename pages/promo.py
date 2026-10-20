"""Promotions page: total sales over time by discount bracket."""

import pandas as pd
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
    chart_container,
    sorted_labels,
    graph_header
)

setup_page("Promotion Analysis")
page_header("Promotion Analysis")

STEP = 10
DISCOUNT_IS_FRACTION = False
PILL_KEY = "promo_selected_brackets"


def bracket_scheme(step: int) -> tuple[list[float], list[str]]:
    edges = list(range(0, 101, step))
    labels = [f"{lo}-{lo + step}%" for lo in range(0, 100, step)]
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

brackets = list(totals.columns)
if not brackets:
    st.warning("No discounted sales in this data range.")
    st.stop()

colours = {
    bracket: CHART_PALETTE[index % len(CHART_PALETTE)]
    for index, bracket in enumerate(brackets)
}

graph_header("Total sales by discount bracket", "discount_comp")



st.markdown("**Choose which discount brackets to highlight**")
st.caption(
    "Each button is a discount range, e.g. 10-20% means items sold with 10% to 20% off. "
    "Click a button to highlight that bracket in colour; click it again again to turn it grey. "
    "Greyed lines stay on the chart for context."
)

selected = st.pills(
    "Discount brackets",
    brackets,
    selection_mode="multi",
    default=brackets,
    key=PILL_KEY,
    label_visibility="collapsed",
    help="Highlighted brackets are drawn in colour. Everything else turns grey."
) or []

st.caption(
    f"Highlighting {len(selected)} of {len(brackets)} brackets."
    "Each poin is the total Rands sold in that discount bracket during the selected period."
)

chart_data = totals
y_title = "Total sales"
chart_data = chart_data[brackets].round(2)
chart_data.index = sorted_labels(all_periods, view_by, range_start, range_end)

if not selected:
    st.info("Every bracket is greyed out. Click a bracket above to bring it back into colour. ")

line_colours = [
    colours[b] if b in selected else GREY_01 for b in brackets
]

with chart_container("promotion-sales"):
    st.line_chart(
        chart_data,
        color=line_colours,
        x_label=X_TITLE[view_by],
        y_label=y_title,
        height=550,
    )

with st.expander("Show chart data"):
    st.dataframe(chart_data, width="stretch")

render_disclaimer()