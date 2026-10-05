"""Shared UI pieces used by every page: page setup, logo, profile menu, disclaimer. Usage in a page: from ui import setup_page, page header, render_disclaimer"""
from datetime import timedelta

import pandas as pd
import streamlit as st

DISCLAIMER_TEXT = "Insight Disclaimer! Remember that the insights and suggestion provided by PPC Ltd. are based on inference and therefore cannot guarantee increased sales. All insights are based on BoschCard transactions only, and should not be used as an approximation of overall business operations."


def apply_theme() -> None:
    """Shared look (header bar colors, nav size). Call once per page, or once in app.py.
    Header styling copied from home.py so every page matches."""
    st.markdown(
        """
        <style>
        [data-testid="stHeader"] {height: 5.5rem; background-color: #BFE3F5 !important;}
        [data-testid="stLogo"], [data-testid="stHeaderLogo"] {height: 4.5rem; max-width: none;}
        [data-testid="stMainBlockContainer"] {padding-top: 7rem;}
        [data-testid="stHeader"] a, [data-testid="stHeader"] button,
        [data-testid="stHeader"] span, [data-testid="stHeader"] p,
        [data-testid="stHeader"] svg {color: #1F2A44 !important; fill: #1F2A44;}
        [data-testid="stHeader"] a, [data-testid="stHeader"] a p,
        [data-testid="stHeader"] a span {font-size: 1.25rem !important; font-weight: 600 !important;}
        [data-testid="stHeader"] a:hover, [data-testid="stHeader"] button:hover {
            background-color: rgba(255, 255, 255, 0.5) !important;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def setup_page(title: str, icon: str = "📈") -> None:
    """Call first in every page. Sets the page layout (safe if already set)."""
    try: 
        st.set_page_config(
            page_title=title, page_icon=icon, layout="wide", initial_sidebar_state="expanded",
        )
    except st.errors.StreamlitAPIException:
        pass # app.py already called it (happens when app.py uses st.navigation)

    apply_theme()

    #Keep logged-out visitors off the page (like after a browser refresh)
    if not st.session_state.get("logged_in"):
        st.switch_page("log_in.py")


def page_header(title: str) -> None:
    """Page title on the left."""
    st.title(title)

def render_disclaimer(text: str = DISCLAIMER_TEXT) -> None:
    """Red '!' fixed at bottom right corner; shows text while hovering over"""
    st.markdown(
        f"""
        <style>
        .disclaimer {{position: fixed; bottom: 24px; right: 24px; z-index: 9999;}}
        .disclaimer .icon {{
            width: 42px; height: 42px; border-radius: 50%;
             background: #d93025; color: #ffffff; font-weight: 800; font-size: 26px;
            display: flex; align-items: center; justify-content: center;
            cursor: help; box-shadow: 0 2px 8px rgba(0,0,0,.3);
        }}
        .disclaimer .text {{
            position: absolute; bottom: 52px; right: 0; width: 280px;
            background: #d93025e6 ; border: 2px solid #d93025; color: #ffffff; padding: 12px; border-radius: 8px;
            font-size: 13px; line-height: 1.4;
            opacity: 0; visibility: hidden; transition: opacity 4s ease 3s, visibility 0s linear 6s;
        }}
        .disclaimer:hover .text {{
            opacity: 1; visibility: visible; transition: opacity .2s ease 0s, visibility 0s;
        }}
        </style>
        <div class="disclaimer">
            <div class="text">{text}</div>
            <div class="icon">!</div>
        </div>
        """,
        unsafe_allow_html=True
    )

#Filter side bar

# Options for the "View by" time filter
TIME_LEVELS = ["Hour", "Day", "Week", "Month", "Year"]

#Filter side bar
def sidebar_date_filter(data_min, data_max, default_days=30, show_view_by=False):
    """Calendar date-range filter (and optionally the 'View by' picker) in the sidebar.

    Returns (range_start, range_end)               when show_view_by=False
    Returns (range_start, range_end, view_by)      when show_view_by=True

    range_end is the day AFTER the chosen end date, so use:
        df["datetime"] >= range_start   and   df["datetime"] < range_end
    view_by is one of "Hour", "Day", "Week", "Month", "Year".
    """
    with st.sidebar:
        st.subheader("Filter")
        date_range = st.date_input(
            "Select date range.",
            value=(max(data_min, data_max - timedelta(days=default_days - 1)), data_max),
            min_value=data_min,
            max_value=data_max,
            format="MM.DD.YYYY",
            help="Pick a start date and an end date.",
        )

        view_by = None
        if show_view_by:
            view_by = st.radio(
                "View by",
                TIME_LEVELS,
                index=1,                      # default: Day
                horizontal=True,
                help="Group the visits by hour, day, week, month or year.",
            )

    # date_input returns only one date while the user is still picking the end date
    if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
        st.info("Select an end date to show the chart.")
        st.stop()

    start, end = date_range
    range_start = pd.Timestamp(start)
    range_end = pd.Timestamp(end) + pd.Timedelta(days=1)

    if show_view_by:
        return range_start, range_end, view_by
    return range_start, range_end