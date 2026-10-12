"""pages/ops_hrs.py

Operating hours page. Uses the shared sidebar filter from ui.py.
"""
from datetime import date, timedelta

import altair as alt  # Altair draws the heatmap
import pandas as pd
import streamlit as st
from streamlit_calendar import calendar as render_calendar

from db import fetch_transactions
from ui import (
    TZ,
    page_header,
    render_disclaimer,
    setup_page,
    sidebar_date_filter,
)

setup_page("Demand")
page_header("Demand")


# LOAD DATA

def load_data() -> pd.DataFrame:
    #grab transaction data from supabase, convert to local timezone - return it
    rows = fetch_transactions("transaction_id,datetime,value")
    df = pd.DataFrame(rows, columns=["transaction_id", "datetime", "value"])

    if df.empty:
        return df

    df["datetime"] = (
        pd.to_datetime(df["datetime"], utc=True)
        .dt.tz_convert(TZ)
        .dt.tz_localize(None)
    )
    df["value"] = pd.to_numeric(df["value"], errors="coerce").fillna(0)
    return df.dropna(subset=["datetime"])


df = load_data()
if df.empty:
    st.warning("No transactions found.")
    st.stop()


# FILTER

DATA_MIN = df["datetime"].min().date()
DATA_MAX = df["datetime"].max().date()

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

# Keep only transactions inside the chosen date range
in_range = df[(df["datetime"] >= range_start) & (df["datetime"] < range_end)].copy()


# PAGE CONTENT

MONTHS = ["January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
HOURS = [f"{h:02d}:00" for h in range(24)]   # "00:00" ... "23:00"


def heat_axes(data: pd.DataFrame, mode: str):
    """
    Returns 6 things:
        x labels (one per transaction), y labels (one per transaction),
        x order (full ordered list of x labels), y order (full ordered list of y labels),
        x axis title, y axis title.
    """
    dt = data["datetime"]

    if mode == "Year / Month":
        first_year = range_start.year
        last_year = (range_end - pd.Timedelta(seconds=1)).year
        x_order = [str(y) for y in range(first_year, last_year + 1)]
        return (dt.dt.year.astype(str), dt.dt.month_name(),   # "2025", "March"
                x_order, MONTHS, "Year", "Month")

    if mode == "Month / Day":
        return (dt.dt.month_name(), dt.dt.day_name(),  # "March", "Tuesday"
                MONTHS, WEEKDAYS, "Month", "Day of week")

    # "Day / Hour". The hour is LOCAL South African time (the data was converted from UTC above).
    return (dt.dt.day_name(), dt.dt.hour.map(lambda h: f"{h:02d}:00"),  # "Tuesday", "14:00"
            WEEKDAYS, HOURS, "Day of week", "Hour of day")


x_vals, y_vals, x_order, y_order, x_title, y_title = heat_axes(in_range, heat_view)

# one row per transaction, tagged with the heatmap column (x) and row (y) it belongs to.
heat_src = pd.DataFrame({
    "x": x_vals,
    "y": y_vals,
    "value": in_range["value"],
    "transaction_id": in_range["transaction_id"],
})

if measure == "Total sales (Rands)":
    # intensity = SUM of the Rand values in that cell
    heat = heat_src.groupby(["x", "y"], as_index=False)["value"].sum()
    heat = heat.rename(columns={"value": "intensity"})
    tooltip_fmt = ",.2f"   # hover number format, e.g. 1,234.50
else:
    # intensity = COUNT of transactions in that cell
    heat = heat_src.groupby(["x", "y"], as_index=False)["transaction_id"].count()
    heat = heat.rename(columns={"transaction_id": "intensity"})
    tooltip_fmt = ",d"     # hover number format, e.g. 1,234

# Cells with no sales show as 0 (lightest colour)
grid = pd.MultiIndex.from_product([x_order, y_order], names=["x", "y"]).to_frame(index=False)
heat = grid.merge(heat, on=["x", "y"], how="left").fillna({"intensity": 0})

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
    st.subheader("Total sales (value)")

    total_sales = in_range["value"].sum()

    with st.container(border=True):
        st.metric("Total sales (value) in selected period", f"R {total_sales:,.2f}")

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
        ("First term commences", "2026-02-09", "2026-02-09", "2027-02-08", "2027-02-08", "#0d6efd"),
        ("First term ends", "2026-03-27", "2026-03-27", "2027-03-25", "2027-03-25", "#0d6efd"),
        ("Graduation ceremonies", "2026-03-23", "2026-03-27", "2027-04-05", "2027-04-13", "#198754"),
        ("Mid-semester 1 recess", "2026-03-28", "2026-04-06", "2027-03-26", "2027-04-04", "#6c757d"),
        ("Second term commences", "2026-04-07", "2026-04-07", "2027-04-05", "2027-04-05", "#0d6efd"),
        ("Second term ends", "2026-05-15", "2026-05-15", "2027-05-14", "2027-05-14", "#0d6efd"),
        ("June A2 assessment period", "2026-05-08", "2026-06-10", "2027-05-17", "2027-06-07", "#6f42c1"),
        ("June A3 assessment period", "2026-06-11", "2026-06-27", "2027-06-08", "2027-06-25", "#6f42c1"),
        ("First semester ends", "2026-06-27", "2026-06-27", "2027-06-25", "2027-06-25", "#343a40"),
        ("Mid-year recess", "2026-06-28", "2026-07-19", "2027-06-26", "2027-07-18", "#6c757d"),
        ("Third term commences", "2026-07-20", "2026-07-20", "2027-07-19", "2027-07-19", "#0d6efd"),
        ("Third term ends", "2026-09-04", "2026-09-04", "2027-09-03", "2027-09-03", "#0d6efd"),
        ("Mid-semester 2 recess", "2026-09-05", "2026-09-13", "2027-09-04", "2027-09-12", "#6c757d"),
        ("Fourth term commences", "2026-09-14", "2026-09-14", "2027-09-13", "2027-09-13", "#0d6efd"),
        ("Fourth term ends", "2026-10-23", "2026-10-23", "2027-10-22", "2027-10-22", "#0d6efd"),
        ("November A2 assessment period", "2026-10-26", "2026-11-18", "2027-10-25", "2027-11-17", "#6f42c1"),
        ("November A3 assessment period", "2026-11-19", "2026-12-05", "2027-11-18", "2027-12-04", "#6f42c1"),
        ("Second semester ends", "2026-12-11", "2026-12-11", "2027-12-10", "2027-12-10", "#343a40"),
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