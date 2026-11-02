"""pages/ops_hrs.py

Operating hours page. Uses the shared sidebar filter from ui.py.
"""
from datetime import date, timedelta

import altair as alt  # Altair draws the heatmap
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from streamlit_calendar import calendar as render_calendar

from db import fetch_calendar_events, fetch_demand_summary, get_transaction_date_bounds
from ui import (
    THEMES,
    current_theme,
    page_header,
    render_disclaimer,
    setup_page,
    sidebar_date_filter,
    local_range_to_utc,
    chart_container,
    graph_header,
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

# Sub-header: the date range the heatmap is showing
shown_start = range_start.date()
shown_end = (range_end - pd.Timedelta(days=1)).date()
st.caption(
    f"This graph shows data from {shown_start:%d/%m/%Y} to {shown_end:%d/%m/%Y}"
)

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
calendar_rows = fetch_calendar_events()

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
        "editable": False,
        "selectable": True,
        "headerToolbar": {
            "left": "today prev,next",
            "center": "title",
            "right": "dayGridMonth,timeGridWeek",
        },
        "initialView": "dayGridMonth",
        "height": "auto",
        "fixedWeekCount": False,
    }
    event_colors = {
        "assessment": "#7b3fa0",
        "graduation": "#a86608",
        "public_holiday": "#2b7a4b",
        "recess": "#b5533c",
        "semester_end": "#1f7a8c",
        "term": "#316ba1",
        "university_reopen": "#1b2f5e",
        "welcoming": "#12807d",
    }
    calendar_events = [
        {
            "title": row["name"],
            "start": row["start_date"],
            "end": (date.fromisoformat(row["end_date"]) + timedelta(days=1)).isoformat(),
            "allDay": True,
            "color": event_colors.get(row["event_type"], "#316ba1"),
        }
        for row in calendar_rows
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
        t = THEMES["dark"]
        custom_css += f"""
        html, body {{
            background: {t['card_bg']} !important;
            color: {t['text']} !important;
            margin: 0 !important;
            overflow: hidden !important;
        }}
        
        .fc {{
            --fc-page-bg-color: {t['card_bg']};
            --fc-neutral-bg-color: {t['input_bg']};
            --fc-neutral-text-color: {t['muted']};
            --fc-border-color: {t['card_border']};
            --fc-today-bg-color: rgba(111, 187, 219, 0.15);
            --fc-highlight-color: rgba(111, 187, 219, 0.25);
            --fc-non-business-color: rgba(0, 0, 0, 0.2);
            --fc-list-event-hover-bg-color: {t['input_bg']};
            --fc-event-border-color: transparent;
            background-color: {t['card_bg']};
            color: {t['text']};
            padding: 0.5rem;
            border-radius: 0;
        }}
        .fc-theme-standard td,
        .fc-theme-standard th,
        .fc-theme-standard .fc-scrollgrid {{
            border-color: {t['card_border']} !important;
        }}
        /* weekday header row (Sun, Mon, ...) */
        .fc .fc-col-header-cell {{
            background-color: {t['input_bg']} !important;
        }}
        .fc .fc-col-header-cell-cushion,
        .fc .fc-daygrid-day-number,
        .fc .fc-toolbar-title,
        .fc .fc-timegrid-slot-label-cushion,
        .fc .fc-timegrid-axis-cushion {{
            color: {t['text']} !important;
        }}
        /* days from the previous / next month */
        .fc .fc-day-other .fc-daygrid-day-number {{
            color: {t['muted']} !important;
            opacity: 0.6;
        }}
        .fc .fc-daygrid-day,
        .fc .fc-timegrid-col,
        .fc .fc-timegrid-slot {{
            background-color: transparent;
        }}
        .fc .fc-day-today {{
            background-color: var(--fc-today-bg-color) !important;
        }}
        .fc .fc-button {{
            box-shadow: none;
        }}
        """
    
    if not calendar_events:
        st.warning(
            "Supabase returned no calendar events for this user. "
            "Check that the CALENDAR_EVENT table has a SELECT policy for "
            "authenticated users; row-level security can hide rows without "
            "returning an error."
        )

    cal_bg = THEMES["dark"]["card_bg"] if current_theme() == "dark" else "transparent"
    st.markdown(
        f"""
        <style>
        iframe[title*="streamlit_calendar"] {{
            background: {cal_bg} !important;
            border-radius: 0;
            display: block;
            vertical-align: top;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    render_calendar(
        events=calendar_events,
        options=calendar_options,
        custom_css=custom_css,
        key="calendar",
    )

    components.html(
        """
        <script>
        const doc = window.parent.document;
        if (window.parent.__ppcCalFit) clearInterval(window.parent.__ppcCalFit);
        window.parent.__ppcCalFit = setInterval(() => {
            const frame = doc.querySelector('iframe[title*="streamlit_calendar"]');
            if (!frame || !frame.contentDocument) return;
            const fc = frame.contentDocument.querySelector('.fc');
            if (!fc) return;
            const h = Math.floor(fc.getBoundingClientRect().height);
            if (h > 0 && Math.abs(frame.offsetHeight - h) > 1) {
                frame.style.setProperty('height', h + 'px', 'important');
            }
        }, 250);
        </script>
        """,
        height=0,
    )

with calendar_col:
    graph_header("Calendar", "academic_cal")
    render_calendar_view()

render_disclaimer()