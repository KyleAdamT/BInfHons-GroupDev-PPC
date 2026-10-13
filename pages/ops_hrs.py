"""pages/ops_hrs.py

Operating hours page. Uses the shared sidebar filter from ui.py.
"""
import altair as alt  # Altair draws the heatmap
import pandas as pd
import streamlit as st
from streamlit_calendar import calendar as render_calendar

from db import fetch_demand_summary, get_transaction_date_bounds
from ui import (
    page_header,
    render_disclaimer,
    setup_page,
    sidebar_date_filter,
    local_range_to_utc,
)

setup_page("Demand")
page_header("Demand")


DATA_MIN, DATA_MAX = get_transaction_date_bounds()
if DATA_MIN is None or DATA_MAX is None:
    st.warning("No transactions found for this pharmacy selection.")
    st.stop()


# FILTER

range_start, range_end = sidebar_date_filter(DATA_MIN, DATA_MAX, default_days=30)

HEAT_VIEWS = ["Year / Month", "Month / Day", "Day / Hour"]
MEASURES = ["Total sales (Rands)", "Number of transactions"]

with st.sidebar:
    # Chooses which two time units are on the x and y axes.
    heat_view = st.radio(
        "Heatmap view (x-axis / y-axis)",
        HEAT_VIEWS,
        index=2,  # "Day / Hour" is selected when the page first opens.
        help="Bigger time unit on the x-axis, smaller time unit on the y-axis.",
    )

    measure = st.radio(
        "Intensity shows",
        MEASURES,
        help="Total sales = sum of value. Number of transactions = how many purchases (visits).",
    )

# fetch pre-aggregated cells for the selected date range and heatmap view.
start_utc, end_utc = local_range_to_utc(range_start, range_end)
summary_rows = fetch_demand_summary(start_utc, end_utc, heat_view)
if not summary_rows:
    st.warning("No transactions found in this date range.")
    st.stop()


# PAGE CONTENT

MONTHS = ["January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
HOURS = [f"{h:02d}:00" for h in range(24)]   # "00:00" ... "23:00"


def heat_axes(mode: str):
    if mode == "Year / Month":
        first_year = range_start.year
        last_year = (range_end - pd.Timedelta(seconds=1)).year
        x_order = [str(y) for y in range(first_year, last_year + 1)]
        return x_order, MONTHS, "Year", "Month"

    if mode == "Month / Day":
        return MONTHS, WEEKDAYS, "Month", "Day of week"

    return WEEKDAYS, HOURS, "Day of week", "Hour of day"


x_order, y_order, x_title, y_title = heat_axes(heat_view)

heat = pd.DataFrame(summary_rows).rename(
    columns={
        "x_label": "x",
        "y_label": "y",
        "total_sales": "sales",
    }
)

if measure == "Total sales (Rands)":
    heat["intensity"] = pd.to_numeric(heat["sales"], errors="raise")
    tooltip_fmt = ",.2f"   # hover number format, e.g. 1,234.50
else:
    heat["intensity"] = pd.to_numeric(heat["visits"], errors="raise")
    tooltip_fmt = ",d"     # hover number format, e.g. 1,234

# Cells with no sales show as 0 (lightest colour)
grid = pd.MultiIndex.from_product([x_order, y_order], names=["x", "y"]).to_frame(index=False)
heat = grid.merge(heat[["x", "y", "intensity"]], on=["x", "y"], how="left")
heat["intensity"] = pd.to_numeric(heat["intensity"], errors="coerce").fillna(0)

# Heading that changes with the selection
st.subheader(f"{measure} by {x_title.lower()} and {y_title.lower()}")

# HEATMAP
heatmap = (
    alt.Chart(heat)
    .mark_rect()   # each row of `heat` is drawn as a coloured rectangle (a cell)
    .encode(
        x=alt.X("x:O", sort=x_order, title=x_title,
                axis=alt.Axis(labelAngle=-45, labelOverlap=False)),
        # y-axis, in the order of y_order (first item at the top)
        y=alt.Y("y:O", sort=y_order, title=y_title),
        color=alt.Color(
            "intensity:Q",
            title=measure,
            scale=alt.Scale(scheme="blues"),
        ),
        # box shown when hovering over a cell
        tooltip=[
            alt.Tooltip("x:N", title=x_title),
            alt.Tooltip("y:N", title=y_title),
            alt.Tooltip("intensity:Q", title=measure, format=tooltip_fmt),
        ],
    )
    # at least 320 px tall, taller when there are many rows (24 hours x 18 px)
    .properties(height=max(320, 18 * len(y_order)))
)

st.altair_chart(heatmap, use_container_width=True)

calendar_col, right_col = st.columns([1.8, 1], gap="large")

with right_col:
    st.subheader(measure)

    with st.container(border=True):
        if measure == "Total sales (Rands)":
            total_sales = float(summary_rows[0]["selected_total_sales"])
            st.metric("Total sales (value) in selected period", f"R {total_sales:,.2f}")
        else:
            total_transactions = sum(int(row["visits"]) for row in summary_rows)
            st.metric("Number of transactions in selected period", f"{total_transactions:,}")

@st.fragment
def render_calendar_view():
    calendar_options = {
        "editable": True,
        "selectable": True,
        "headerToolbar": {
            "left": "today prev,next",
            "center": "title",
            "right": "dayGridMonth,timeGridWeek",
        },
        "initialView": "dayGridMonth",
        "height": 500
    }
    calendar_events = [

    {
        "title": "Sample Event",
        "start": "2026-03-28",
        "end": "2026-04-07",
        "color": "#6c757d"
    },
    
    ]
    custom_css = """
        .fc-event-past {
            opacity: 0.8;
        }
        .fc-event-time {
            font-style: italic;
        }
        .fc-event-title {
            font-weight: 700;
        }
        .fc-toolbar-title {
            font-size: 1.5rem;
        }
    """

    render_calendar(
        events=calendar_events,
        options=calendar_options,
        custom_css=custom_css,
        key="calendar",
    )

with calendar_col:
    st.subheader("Calendar")
    render_calendar_view()

render_disclaimer()