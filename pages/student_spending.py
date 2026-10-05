"""pages/student_spending.py

Student Spending page.

"""
from datetime import timedelta

import pandas as pd
import streamlit as st

from db import PPC_STUDENTS, PPC_TRANSACTIONS
from ui import page_header, render_disclaimer, setup_page


setup_page("Spending")

# SETTINGS

TZ = "Africa/Johannesburg"        # transactions are stored in UTC; show local time
GIRL_COLOR = "#ff5757"            # bar colour for girls
BOY_COLOR = "#1f5f99"             # bar colour for boys

# Options for the "View by" time filter
TIME_LEVELS = ["Hour", "Day", "Week", "Month", "Year"]

# frequency used to create an (empty) slot for every period in the range
FREQ = {"Hour": "h", "Day": "D", "Week": "W-MON", "Month": "MS", "Year": "YS"}

# Text shown under the x-axis for each time filter option
X_TITLE = {
    "Hour": "Time of day",
    "Day": "Day",
    "Week": "Weeks",
    "Month": "Month",
    "Year": "Year",
}


# LOAD DATA FROM SUPABASE

def normalise_gender(value):
    """Turn whatever is stored in students.gender into 'Girls' or 'Boys'."""
    s = str(value or "").strip().lower()
    if s[:1] in ("f", "g"):       # female / girl
        return "Girls"
    if s[:1] in ("m", "b"):       # male / boy
        return "Boys"
    return None                   # anything else is left out of the chart


@st.cache_data(ttl=600, show_spinner="Loading transactions...")
def load_data() -> pd.DataFrame:
    """Join transactions to students so every transaction has a gender."""
    students = pd.DataFrame(PPC_STUDENTS.data)[["id_number", "gender"]]
    transactions = pd.DataFrame(PPC_TRANSACTIONS.data)[
        ["transaction_id", "student_id", "datetime"]
    ]

    df = transactions.merge(
        students, left_on="student_id", right_on="id_number", how="inner"
    )

    # Convert the UTC timestamp to local time and drop the timezone info
    df["datetime"] = (
        pd.to_datetime(df["datetime"], utc=True)
        .dt.tz_convert(TZ)
        .dt.tz_localize(None)
    )
    df["gender"] = df["gender"].map(normalise_gender)
    return df.dropna(subset=["gender", "datetime"])


# TIME GROUPING HELPERS

def period_start(ts: pd.Series, level: str) -> pd.Series:
    """Round each timestamp down to the start of its hour / day / week /
    month / year, so transactions can be counted per period."""
    day = ts.dt.floor("D")
    if level == "Hour":
        return ts.dt.floor("h")
    if level == "Day":
        return day
    if level == "Week":           # weeks start on Monday
        return day - pd.to_timedelta(ts.dt.weekday, unit="D")
    if level == "Month":          # 1st of the month
        return day - pd.to_timedelta(ts.dt.day - 1, unit="D")
    return day - pd.to_timedelta(ts.dt.dayofyear - 1, unit="D")   # 1 Jan


def period_start_one(ts: pd.Timestamp, level: str) -> pd.Timestamp:
    """Same as period_start() but for a single timestamp."""
    return period_start(pd.Series([ts]), level).iloc[0]


def make_labels(periods: pd.DatetimeIndex, level: str, multi_day: bool, multi_year: bool) -> list:
    """Visible x-axis text for each period of the chosen 'View by' option.

    Hour  -> '14:00' (one day) or 'Monday 08/04 14:00' (several days)
    Day   -> 'Monday 08/04'
    Week  -> '08/04 - 08/10'  (first day - last day of that week, Monday to Sunday)
    Month -> 'August 2026'
    Year  -> '2026'
    Dates are month/day, the same order as the calendar filter.
    A year is added to the day and week labels only if the range crosses two years.
    """
    year = "/%Y" if multi_year else ""
    if level == "Hour":
        return list(periods.strftime("%A %m/%d %H:%M" if multi_day else "%H:%M"))
    if level == "Day":
        return list(periods.strftime("%A %m/%d" + year))
    if level == "Week":
        week_ends = periods + pd.Timedelta(days=6)
        return [
            f"{s_:%m/%d}{year.replace('/%Y', '/' + str(s_.year)) if multi_year else ''} - "
            f"{e_:%m/%d}{year.replace('/%Y', '/' + str(e_.year)) if multi_year else ''}"
            for s_, e_ in zip(periods, week_ends)
        ]
    if level == "Month":
        return list(periods.strftime("%B %Y"))
    return list(periods.strftime("%Y"))


# Invisible characters so the bars stay in time order 

_SORT_CHARS = ["\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"]


def sort_prefix(position: int, length: int = 5) -> str:
    """Invisible prefix that encodes the position of a period in time order."""
    digits = []
    for _ in range(length):
        digits.append(_SORT_CHARS[position % 5])
        position //= 5
    return "".join(reversed(digits))


# PAGE

df = load_data()

if df.empty:
    st.warning("No transactions found.")
    st.stop()

# Earliest and latest transaction dates; the calendar can't go outside these
DATA_MIN = df["datetime"].min().date()
DATA_MAX = df["datetime"].max().date()

# Filters live in the sidebar, so they stay visible while scrolling.
# Metrics and charts go in the main area (chart_col).
chart_col = st.container()

with st.sidebar:
    st.subheader("Filter")

    # Calendar filter: pick a start and end date (shown as MM.DD.YYYY).
    # Starts on the most recent 30 days of data.
    date_range = st.date_input(
        "Select date range.",
        value=(max(DATA_MIN, DATA_MAX - timedelta(days=29)), DATA_MAX),
        min_value=DATA_MIN,
        max_value=DATA_MAX,
        format="DD.MM.YYYY",
        help="Pick a start date and an end date.",
    )

    # Time filter
    view_by = st.radio(
        "View by",
        TIME_LEVELS,
        index=1,                      # default: Day
        horizontal=True,
        help="Group the visits by hour, day, week, month or year.",
    )

# date_input returns only one date while the user is still choosing the end date
if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    with chart_col:
        st.info("Select an end date to show the chart.")
    st.stop()

start, end = date_range

# FILTER + COUNT TRANSACTIONS

range_start = pd.Timestamp(start)
range_end = pd.Timestamp(end) + pd.Timedelta(days=1)    # end date is included

# Week view: stretch the range to whole weeks (Monday to Sunday) 
if view_by == "Week":
    range_start = range_start - pd.Timedelta(days=range_start.weekday())
    range_end = range_end + pd.Timedelta(days=(7 - range_end.weekday()) % 7)

# Keep only transactions inside the date range chosen in the calendar
in_range = df[(df["datetime"] >= range_start) & (df["datetime"] < range_end)].copy()
in_range["period"] = period_start(in_range["datetime"], view_by)

# Count transactions per period, with one column for Girls and one for Boys
counts = (
    in_range.groupby(["period", "gender"]).size().unstack("gender", fill_value=0)
    .reindex(columns=["Girls", "Boys"], fill_value=0)
)

# Add a zero row for periods with no visits, so gaps show up as empty space
all_periods = pd.date_range(
    period_start_one(range_start, view_by),
    period_start_one(range_end - pd.Timedelta(seconds=1), view_by),
    freq=FREQ[view_by],
)
counts = counts.reindex(all_periods, fill_value=0)

# SHOW METRICS + BAR CHART

chart_data = counts[["Girls", "Boys"]]      # x-axis = time period (the index)

with chart_col:
    # Totals for the selected date range
    total_col, girls_col, boys_col = st.columns(3)
    total_col.metric("Total visits", f"{int(chart_data.values.sum()):,}")
    girls_col.metric("Girls", f"{int(chart_data['Girls'].sum()):,}")
    boys_col.metric("Boys", f"{int(chart_data['Boys'].sum()):,}")

    # Bar chart: x = time (hour/day/week/month/year chosen in "View by"),
    # y = frequency of visits (number of transactions), girls red, boys blue.
    # If anything goes wrong, the error is shown on the page instead of a blank gap.
    last_day = range_end - pd.Timedelta(days=1)
    visible_labels = make_labels(
        chart_data.index,
        view_by,
        multi_day=last_day.date() > range_start.date(),
        multi_year=last_day.year != range_start.year,
    )
    chart_data.index = [sort_prefix(i) + text for i, text in enumerate(visible_labels)]

    # Heading for the bar chart
    st.subheader("Frequency of visits")

    try:
        st.bar_chart(
            chart_data,                            # columns: Girls, Boys
            color=[GIRL_COLOR, BOY_COLOR],         # same order as the columns
            stack=False,                           # side by side, not stacked
            x_label=X_TITLE[view_by],
            y_label="Frequency of visits (number of transactions)",
            height=450,
        )
    except Exception as e:
        st.exception(e)

    # The numbers behind the chart (handy for checking the data is correct)
    with st.expander("Show chart data"):
        st.dataframe(chart_data, use_container_width=True)


# AVERAGE BASKET VALUE (LINE GRAPH)
# Sits underneath the bar chart and uses the same calendar filter ("in_range",
# which already respects the date range and the whole-week rule) and the same
# "View by" periods and x-axis labels as the bar chart above.

AVERAGE_COLOR = "#000000"         # line colour for the average of all students


@st.cache_data(ttl=600, show_spinner=False)
def load_values() -> pd.DataFrame:
    """The value (basket value) of every transaction, keyed by transaction_id."""
    values = pd.DataFrame(PPC_TRANSACTIONS.data)[["transaction_id", "value"]]
    values["value"] = pd.to_numeric(values["value"], errors="coerce")
    return values


with chart_col:
    # Heading first, so something always shows even if a step below fails
    st.subheader("Average basket value")

    # Anything that goes wrong below is shown on the page, right under the bar chart
    try:
        # Add the transaction value to the transactions that passed the filter
        priced = in_range.merge(load_values(), on="transaction_id", how="left")
        priced = priced.dropna(subset=["value"])

        # Average basket value per period: girls, boys and everyone together
        avg_by_gender = (
            priced.groupby(["period", "gender"])["value"].mean().unstack("gender")
            .reindex(columns=["Girls", "Boys"])
        )
        avg_all = priced.groupby("period")["value"].mean()

        avg_data = pd.DataFrame(
            {"Average": avg_all, "Girls": avg_by_gender["Girls"], "Boys": avg_by_gender["Boys"]}
        ).reindex(all_periods).fillna(0)       # periods with no sales drop to 0 (no gap)

        # Same x-axis labels (and time order) as the bar chart
        avg_data.index = chart_data.index
        avg_data = avg_data.round(2)

        if priced.empty:
            st.info("No transactions with a value in this date range.")
        else:
            # Line graph: x = time (chosen in "View by"), y = average transaction value.
            # Black = average of all students, red = girls, blue = boys.
            st.line_chart(
                avg_data,                                      # columns: Average, Girls, Boys
                color=[AVERAGE_COLOR, GIRL_COLOR, BOY_COLOR],  # same order as the columns
                x_label=X_TITLE[view_by],
                y_label="Average basket value (transaction value)",
                height=450,
            )
            st.caption(f"Based on {len(priced):,} transactions in the selected range.")

        # The numbers behind the line graph
        with st.expander("Show average basket value data"):
            st.dataframe(avg_data, use_container_width=True)
    except Exception as e:
        st.exception(e)


# AVERAGE BASKET VALUE BY AGE GROUP (TWO LINE GRAPHS: GIRLS | BOYS)
# Same calendar filter 

# Age groups and their line colours 
AGE_GROUPS = ["17-20", "21-25", "26-30"]
AGE_COLORS = ["#ff5757", "#1f5f99", "#6fbbdb"]


@st.cache_data(ttl=600, show_spinner=False)
def load_birthdays() -> pd.DataFrame:
    """Date of birth of every student"""
    students = pd.DataFrame(PPC_STUDENTS.data)[["id_number", "dob"]]
    students["dob"] = pd.to_datetime(students["dob"], errors="coerce", dayfirst=True)
    return students.rename(columns={"id_number": "student_id"})


def age_group_of(age: pd.Series) -> pd.Series:
    """Put each age into 17-20, 21-25 or 26-30 (any other age becomes empty)."""
    return pd.cut(age, bins=[16, 20, 25, 30], labels=AGE_GROUPS)


with chart_col:
    # One heading above graphs
    st.subheader("Average basket value (Age)")

    # Anything that goes wrong below is shown on the page, right under the graphs
    try:
        # Transactions that passed the filter, plus their value and the student's birthday
        by_age = in_range.merge(load_values(), on="transaction_id", how="left")
        by_age = by_age.merge(load_birthdays(), on="student_id", how="left")
        by_age = by_age.dropna(subset=["value", "dob"])

        # Age of the student on the day of the transaction
        tx_date, dob = by_age["datetime"], by_age["dob"]
        had_birthday = (tx_date.dt.month > dob.dt.month) | (
            (tx_date.dt.month == dob.dt.month) & (tx_date.dt.day >= dob.dt.day)
        )
        by_age["age"] = tx_date.dt.year - dob.dt.year - (~had_birthday).astype(int)
        by_age["age_group"] = age_group_of(by_age["age"])
        in_groups = by_age.dropna(subset=["age_group"])

        def age_lines(gender: str) -> pd.DataFrame:
            """Average basket value per period, one column per age group."""
            rows = in_groups[in_groups["gender"] == gender]
            lines = (
                rows.groupby(["period", "age_group"], observed=True)["value"].mean()
                .unstack("age_group")
                .reindex(columns=AGE_GROUPS)
                .reindex(all_periods).fillna(0)        # no sales -> drops to 0 
            )
            lines.index = chart_data.index             # same x-axis labels as above
            return lines.round(2)

        girls_lines, boys_lines = age_lines("Girls"), age_lines("Boys")

        girls_graph, boys_graph = st.columns(2)

        # Left graph: girls only
        with girls_graph:
            st.markdown("##### Girls")
            if (in_groups["gender"] == "Girls").any():
                st.line_chart(
                    girls_lines,                       # columns: 17-20, 21-25, 26-30
                    color=AGE_COLORS,                  # same order as the columns
                    x_label=X_TITLE[view_by],
                    y_label="Average basket value (transaction value)",
                    height=400,
                )
            else:
                st.info("No girls aged 17-30 with a transaction in this date range.")

        # Right graph: boys only
        with boys_graph:
            st.markdown("##### Boys")
            if (in_groups["gender"] == "Boys").any():
                st.line_chart(
                    boys_lines,
                    color=AGE_COLORS,
                    x_label=X_TITLE[view_by],
                    y_label="Average basket value (transaction value)",
                    height=400,
                )
            else:
                st.info("No boys aged 17-30 with a transaction in this date range.")

        st.caption(
            f"Based on {len(in_groups):,} transactions by students aged 17-30 "
            "(age on the day of the transaction). Transactions by other ages, or "
            "without a date of birth, are not shown."
        )

        # The numbers behind the two graphs
        with st.expander("Show average basket value (Age) data"):
            girls_table, boys_table = st.columns(2)
            girls_table.write("Girls")
            girls_table.dataframe(girls_lines, use_container_width=True)
            boys_table.write("Boys")
            boys_table.dataframe(boys_lines, use_container_width=True)
    except Exception as e:
        st.exception(e)

render_disclaimer()