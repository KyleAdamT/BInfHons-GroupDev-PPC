"""pages/ops_hrs.py

Operating hours page. Uses the shared sidebar filter from ui.py.
"""
from datetime import date, timedelta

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
    chart_container,
    graph_header,
    current_theme,
)

DARK_CALENDAR_CSS = """
    .fc {background-color: #1a2535; color: #e6edf3; padding: .5rem; border-radius: 8px;}
    .fc-theme-standard td, .fc-theme-standard th,
    .fc-theme-standard .fc-scrollgrid {border-color: #2f3f55;}
    .fc .fc-daygrid-day-number, .fc .fc-col-header-cell-cushion {color: #e6edf3;}
    .fc .fc-button-primary {background-color: #316ba1; border-color: #316ba1;}
    .fc .fc-day-today {background-color: rgba(111,187,219,.15) !important;}
"""

setup_page("PPC Ltd.")
page_header("Capacity Trends")


DATA_MIN, DATA_MAX = get_transaction_date_bounds()
if DATA_MIN is None or DATA_MAX is None:
    st.warning("No transactions found for this pharmacy selection.")
    st.stop()


# FILTER

range_start, range_end = sidebar_date_filter(
    DATA_MIN,
    DATA_MAX,
    default_days=30,
    default_range="Month",
)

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
graph_header(f"{measure} by {x_title.lower()} and {y_title.lower()}", "peak_visits")

# ---- HEATMAP COLOURS: the dark mode look ----
# First colour = lowest / empty cells, last colour = busiest cells.
# Use any number of hex colours (2 or more), from darkest to brightest.
DARK_HEAT_COLOURS = ["#15355a", "#1f5f99", "#3d8fd1", "#7cc0f0", "#cdeaff"]

is_dark = current_theme() == "dark"
if is_dark:
    lo = float(heat["intensity"].min())
    hi = float(heat["intensity"].max())
    if hi == lo:
        hi = lo + 1
    n = len(DARK_HEAT_COLOURS)
    heat_scale = alt.Scale(
        domain=[lo + (hi - lo) * i / (n - 1) for i in range(n)],
        range=DARK_HEAT_COLOURS,
    )
else:
    heat_scale = alt.Scale(scheme="blues")   # light mode: unchanged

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
            scale=heat_scale,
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

if is_dark:
    heatmap = (
        heatmap
        .configure(background="#0e1621")
        .configure_axis(
            labelColor="#e6edf3", titleColor="#e6edf3",
            domainColor="#5b6678", tickColor="#5b6678",
        )
        .configure_legend(labelColor="#e6edf3", titleColor="#e6edf3")
        .configure_view(stroke=None)
    )
with chart_container("demand-heatmap"):
    st.altair_chart(
        heatmap, 
        use_container_width=True,
        theme=None if is_dark else "streamlit")

calendar_col, right_col = st.columns([1.8, 1], gap="large")

with right_col:
    st.subheader(measure)

    with chart_container("demand-total"):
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
    calendar_dates = [
        ("University reopens", "2026-01-05", "2026-01-05", "2027-01-04", "2027-01-04", "#0d6efd"),
        ("First term commences", "2026-02-09", "2026-02-09", "2027-02-08", "2027-02-08", "#316ba1"),
        ("First term ends", "2026-03-27", "2026-03-27", "2027-03-25", "2027-03-25", "#316ba1"),
        ("Graduation ceremonies", "2026-03-23", "2026-03-27", "2027-04-05", "2027-04-13", "#a5660d"),
        ("Mid-semester 1 recess", "2026-03-28", "2026-04-06", "2027-03-26", "2027-04-04", "#6b7f95"),
        ("Second term commences", "2026-04-07", "2026-04-07", "2027-04-05", "2027-04-05", "#316ba1"),
        ("Second term ends", "2026-05-15", "2026-05-15", "2027-05-14", "2027-05-14", "#316ba1"),
        ("June A2 assessment period", "2026-05-08", "2026-06-10", "2027-05-17", "2027-06-07", "#1e3a5f"),
        ("June A3 assessment period", "2026-06-11", "2026-06-27", "2027-06-08", "2027-06-25", "#1e3a5f"),
        ("First semester ends", "2026-06-27", "2026-06-27", "2027-06-25", "2027-06-25", "#1f7a8c"),
        ("Mid-year recess", "2026-06-28", "2026-07-19", "2027-06-26", "2027-07-18", "#6b7f95"),
        ("Third term commences", "2026-07-20", "2026-07-20", "2027-07-19", "2027-07-19", "#316ba1"),
        ("Third term ends", "2026-09-04", "2026-09-04", "2027-09-03", "2027-09-03", "#316ba1"),
        ("Mid-semester 2 recess", "2026-09-05", "2026-09-13", "2027-09-04", "2027-09-12", "#6b7f95"),
        ("Fourth term commences", "2026-09-14", "2026-09-14", "2027-09-13", "2027-09-13", "#316ba1"),
        ("Fourth term ends", "2026-10-23", "2026-10-23", "2027-10-22", "2027-10-22", "#316ba1"),
        ("November A2 assessment period", "2026-10-26", "2026-11-18", "2027-10-25", "2027-11-17", "#1e3a5f"),
        ("November A3 assessment period", "2026-11-19", "2026-12-05", "2027-11-18", "2027-12-04", "#1e3a5f"),
        ("Second semester ends", "2026-12-11", "2026-12-11", "2027-12-10", "2027-12-10", "#1f7a8c"),
    ]
    calendar_events = []
    for title, start_2026, end_2026, start_2027, end_2027, color in calendar_dates:
        for start, inclusive_end in ((start_2026, end_2026), (start_2027, end_2027)):
            calendar_events.append({
                "title": title,
                "start": start,
                "end": (date.fromisoformat(inclusive_end) + timedelta(days=1)).isoformat(),
                "allDay": True,
                "color": color,
            })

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
        .fc-daygrid-event {
            white-space: normal;
        }
        .fc-daygrid-event .fc-event-title,
        .fc-timegrid-event .fc-event-title {
            white-space: normal;
            overflow: visible;
            overflow-wrap: anywhere;
        }
        .fc-toolbar-title {
            font-size: 1.5rem;
        }
        .fc .fc-button {
            box-shadow: 0 2px 5px rgba(0, 0, 0, 0.25);
        }
        .fc .fc-button:hover {
            box-shadow: 0 3px 7px rgba(0, 0, 0, 0.3);
        }
    """

    if current_theme() == "dark":
        custom_css += DARK_CALENDAR_CSS

    render_calendar(
        events=calendar_events,
        options=calendar_options,
        custom_css=custom_css,
        key="calendar",
    )

with calendar_col:
    graph_header("Calendar", "academic_cal")
    render_calendar_view()

render_disclaimer()