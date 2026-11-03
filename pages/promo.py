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
    current_theme,
    sidebar_date_filter,
    chart_container,
    sorted_labels,
    graph_header
)

setup_page("PPC Ltd.")
page_header("Promotions & Pricing")
promo_text = "#4A7BB0" if current_theme() == "light" else "#e6edf3"
st.markdown(
    f"""
    <style>
    [data-testid="stMainBlockContainer"] :is(h1, h2, h3, h4, h5, h6, p, li, strong, label) {{
        color: {promo_text} !important;
        -webkit-text-fill-color: {promo_text} !important;
    }}
    [data-testid="stMainBlockContainer"] [data-testid="stBaseButton-pills"] {{
        color: {promo_text} !important;
        -webkit-text-fill-color: {promo_text} !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# matches how discounts are formatted in the db, e.g. 10% is stored as 0.1, not 10.
STEP = 10
DISCOUNT_IS_FRACTION = True

PILL_KEY = "promo_selected_brackets"

# creates numeric boundaries and labels for the discount brackets, e.g. 0-10%, 10-20%, etc.
def bracket_scheme(step: int) -> tuple[list[float], list[str]]:
    edges = list(range(0, 101, step))
    labels = [f"{lo}-{lo + step}%" for lo in range(0, 100, step)]
    return edges, labels

# handles the date range selection and fetches the data from the db
# if there is no data, it stops the page with a warning.
DATA_MIN, DATA_MAX = get_transaction_date_bounds()
if DATA_MIN is None or DATA_MAX is None:
    st.warning("No transactions found for this Organisation selection.")
    st.stop()

range_start, range_end, view_by = sidebar_date_filter(
    DATA_MIN,
    DATA_MAX,
    show_view_by=True,
    default_range="6 Months",
)

# convert the local date range to UTC for the db query, then fetch the data. 
# if there is no data, stop the page with a warning.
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

# create summary dataframe, convert the period_start to datetime and total_sales to numeric 
# create a list of all periods in the selected range.
summary = pd.DataFrame(summary_rows)
summary["period_start"] = pd.to_datetime(summary["period_start"])
summary["total_sales"] = pd.to_numeric(summary["total_sales"], errors="raise")
all_periods = all_periods_in_range(range_start, range_end, view_by)

# the db returns one row per period and discount bracket. the pivot creates
# one chart series per bracket, while reindexing keeps periods with no sales visible.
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

# keep the current selection aligned with the brackets available in the new
# date range, removing options that are no longer present.
def _selected_all() -> None:
    st.session_state[PILL_KEY] = list(brackets)

def _clear_all() -> None:
    st.session_state[PILL_KEY] = []


if PILL_KEY not in st.session_state:
    st.session_state[PILL_KEY] = list(brackets)
else:
    st.session_state[PILL_KEY] = [
        b for b in st.session_state[PILL_KEY] if b in brackets
    ]

header_graph_col, _header_controls_col = st.columns([4, 1])
with header_graph_col:
    graph_header("Total sales by discount bracket", "discount_comp")

chart_data = totals
y_title = "Total sales"
chart_data = chart_data[brackets].round(2)
chart_data.index = sorted_labels(all_periods, view_by, range_start, range_end)

graph_col, controls_col = st.columns([4, 1])

with controls_col:
    st.markdown("**Choose which discount brackets to highlight**")
    st.caption(
        "Each button is a discount range, e.g. 10-20% means items sold with 10% to 20% off. "
        "Click a button to highlight that bracket in colour; click it again to turn it grey. "
        "Greyed lines stay on the chart for context."
    )

    selected = st.pills(
        "Discount brackets",
        brackets,
        selection_mode="multi",
        key=PILL_KEY,
        label_visibility="collapsed",
        help="Highlighted brackets are drawn in colour. Everything else turns grey.",
        wrap=True,
    ) or []

    st.html(
        """
        <style>
        .st-key-promo_select_all button,
        .st-key-promo_deselect_all button {
            min-height: 1.8rem !important;
            height: 1.8rem !important;
            padding: 0 0.45rem !important;
            font-size: 0.8rem !important;
        }
        .st-key-promo_select_all [data-testid="stIconMaterial"],
        .st-key-promo_deselect_all [data-testid="stIconMaterial"] {
            font-size: 1rem !important;
        }
        </style>
        """
    )

    with st.container(horizontal=True, gap="small"):
        st.button(
            "All",
            on_click=_selected_all,
            icon=":material/done_all:",
            key="promo_select_all",
            width="content",
            wrap=False,
        )
        st.button(
            "None",
            on_click=_clear_all,
            icon=":material/remove_done:",
            key="promo_deselect_all",
            width="content",
            wrap=False,
        )

    st.caption(f"Highlighting {len(selected)} of {len(brackets)} brackets.")

    if not selected:
        st.info("Every bracket is greyed out. Click a bracket above to bring it back into colour.")

# unselected brackets remain on the chart in grey so users can compare them
# without losing the overall context. convenient.
line_colours = [colours[b] if b in selected else GREY_01 for b in brackets]

with graph_col:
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