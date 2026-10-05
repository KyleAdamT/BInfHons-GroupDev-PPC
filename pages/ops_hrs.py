"""pages/ops_hrs.py

Operating hours page. Uses the shared sidebar filter from ui.py.
"""
import pandas as pd
import streamlit as st

from db import PPC_TRANSACTIONS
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

@st.cache_data(ttl=600, show_spinner="Loading transactions...")
def load_data() -> pd.DataFrame:
    df = pd.DataFrame(PPC_TRANSACTIONS.data)[["transaction_id", "datetime"]]
    df["datetime"] = (
        pd.to_datetime(df["datetime"], utc=True)
        .dt.tz_convert(TZ)
        .dt.tz_localize(None)
    )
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


render_disclaimer()