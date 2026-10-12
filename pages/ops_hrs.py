"""pages/ops_hrs.py

Operating hours page. Uses the shared sidebar filter from ui.py.
"""
import altair as alt  # Altair draws the heatmap
import pandas as pd
import streamlit as st
from streamlit_calendar import calendar as render_calendar

from db import fetch_transactions, get_transaction_date_bounds
from ui import (
    TZ,
    page_header,
    render_disclaimer,
    setup_page,
    sidebar_date_filter,
    local_range_to_utc,
)

setup_page("Demand")
page_header("Demand")


# LOAD DATA

def load_data(start_utc: str, end_utc: str) -> pd.DataFrame:
    #grab transaction data from supabase, convert to local timezone - return it
    rows = fetch_transactions(
        "transaction_id,datetime,value",
        start_utc=start_utc,
        end_utc=end_utc,
    )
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


DATA_MIN, DATA_MAX = get_transaction_date_bounds()
if DATA_MIN is None or DATA_MAX is None:
    st.warning("No transactions found for this pharmacy selection.")
    st.stop()


# FILTER

range_start, range_end = sidebar_date_filter(DATA_MIN, DATA_MAX, default_days=30)

# get the transaction data in UTC for the selected date range, convert to local time
start_utc, end_utc = local_range_to_utc(range_start, range_end)
df = load_data(start_utc, end_utc)
if df.empty:
    st.warning("No transactions found in this date range.")
    st.stop()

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