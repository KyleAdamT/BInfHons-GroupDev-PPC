"""pages/ops_hrs.py

Operating hours page. Uses the shared sidebar filter from ui.py.
"""
import pandas as pd
import streamlit as st
from streamlit_calendar import calendar as render_calendar

from db import PPC_TRANSACTIONS
from ui import (
    TZ,
    X_TITLE,
    all_periods_in_range,
    page_header,
    period_start,
    render_disclaimer,
    setup_page,
    sidebar_date_filter,
    sorted_labels,
)

setup_page("Demand")
page_header("Demand")


# LOAD DATA

@st.cache_data(ttl=600, show_spinner="Loading transactions...")
def load_data() -> pd.DataFrame:
    df = pd.DataFrame(PPC_TRANSACTIONS.data)[["transaction_id", "datetime", "value"]]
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

range_start, range_end, view_by = sidebar_date_filter(
    DATA_MIN, DATA_MAX, default_days=30, show_view_by=True
)

# Keep only transactions inside the chosen date range
in_range = df[(df["datetime"] >= range_start) & (df["datetime"] < range_end)].copy()


# PAGE CONTENT
# Add this page's own graphs below. You already have:
#   in_range  -> transactions inside the selected dates
#   view_by   -> "Hour" / "Day" / "Week" / "Month" or "Year"
# For time grouping, import what you need from ui, for example:
#   period_start, all_periods_in_range, sorted_labels, X_TITLE

st.subheader("Total sales (value)")

#Total value per period
in_range["period"] = period_start(in_range["datetime"], view_by)
sales = in_range.groupby("period")["value"].sum()
#0 value is shown 
periods = all_periods_in_range(range_start, range_end, view_by)
sales = sales.reindex(periods, fill_value=0)

#keep in time order
sales.index = sorted_labels(periods, view_by, range_start, range_end)

st.line_chart(
    sales,
    color="#1f5f99",
    x_label=X_TITLE[view_by],
    y_label="Total sales (Rands)",
)

left_col, calendar_col = st.columns([1, 1.8], gap="large")

with left_col:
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