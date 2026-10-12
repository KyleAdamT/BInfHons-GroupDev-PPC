"""pages/student_spending.py

Student Spending page.

Page layout (top to bottom):
    1. Metrics + bar chart       -> Frequency of visits Graph
    2. Line graph                -> Average basket value Graph
    3. Two line graphs           -> Average basket value (Age) Graphs (Females | Males)

"""
import pandas as pd
import streamlit as st

from db import (
    fetch_spending_summary,
    fetch_student_insights,
    fetch_transactions,
    get_transaction_date_bounds,
)


# ============================================================================
# >>> IMPORTS FROM ui.py <<<
#   setup_page            -> page config, theme and login check
#   render_disclaimer     -> red "!" icon bottom right
#   sidebar_date_filter   -> the sidebar: calendar + "View by" radio
#   TZ                    -> time zone ("Africa/Johannesburg")
#   X_TITLE               -> text under the x-axis for each "View by" option
#   period_start          -> rounds each timestamp down to its hour/day/week/month/year
#   all_periods_in_range  -> one slot for every period in the range (gaps show as 0)
#   sorted_labels         -> x-axis text + invisible prefix so bars stay in time order
# ============================================================================
from ui import (
    TZ,
    X_TITLE,
    all_periods_in_range,
    period_start,
    render_disclaimer,
    setup_page,
    sidebar_date_filter,
    sorted_labels,
    page_header,
    local_range_to_utc,
)


# ============================================================================
# PAGE SETUP
# ============================================================================
setup_page("Spending")      # <- from ui.py
page_header("Spending")     # <- from ui.py

# ============================================================================
# SETTINGS (for female/male)
# ============================================================================
GIRL_COLOR = "#ff5757"      # bar / line colour for Females
BOY_COLOR = "#1f5f99"       # bar / line colour for Males
OTHER_COLOR = "#6fbbdb"     # bar / line colour for Other


# ============================================================================
# LOAD DATA FROM SUPABASE
# ============================================================================

def normalise_gender(value):
    """Turn whatever is stored in students.gender into 'Females', 'Males' or 'Other'."""
    s = str(value or "").strip().lower()
    if s in ("f", "female", "girl", "g"):
        return "Females"
    if s in ("m", "male", "boy", "b"):
        return "Males"
    return "Other"                          # "other", blank or anything unrecognised                         #Other or missing


def load_age_data(start_utc: str, end_utc: str) -> pd.DataFrame:
    # load row-level data specifically for the age charts
    transaction_rows = fetch_transactions(
        "transaction_id,student_id,vendor_id,datetime,value",
        start_utc=start_utc,
        end_utc=end_utc,
    )
    student_rows = fetch_student_insights(
        "vendor_id,student_id,gender,dob"
    )
    columns = [
        "transaction_id",
        "student_id",
        "vendor_id",
        "datetime",
        "value",
        "gender",
        "dob",
    ]
    # the summary charts do not depend on student profile completeness.
    if not transaction_rows or not student_rows:
        empty = pd.DataFrame(columns=columns)
        empty["datetime"] = pd.to_datetime(empty["datetime"])
        empty["dob"] = pd.to_datetime(empty["dob"])
        empty["value"] = pd.to_numeric(empty["value"])
        return empty
    transactions = pd.DataFrame(transaction_rows)
    students = pd.DataFrame(student_rows)

    # merge tables on student_id and vendor_id, keeping only transactions that have a matching student record
    df = transactions.merge(
        students,
        on=["student_id", "vendor_id"],
        how="inner",
    )

    # convert datetime to local timezone, value to numeric, dob to datetime, and normalise gender
    df["datetime"] = (
        pd.to_datetime(df["datetime"], utc=True)
        .dt.tz_convert(TZ)
        .dt.tz_localize(None)
    )
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["dob"] = pd.to_datetime(df["dob"], errors="coerce", dayfirst=True)
    df["gender"] = df["gender"].map(normalise_gender)

    return df.dropna(subset=["gender", "datetime"])


DATA_MIN, DATA_MAX = get_transaction_date_bounds()
if DATA_MIN is None or DATA_MAX is None:
    st.warning("No transactions found for this pharmacy selection.")
    st.stop()

# Metrics and charts go in the main area (chart_col)
chart_col = st.container()


# ============================================================================
# >>> THE FILTER (CALLED FROM ui.py) <<<
#   range_start -> first moment to include (already stretched to a Monday in Week view)
#   range_end   -> the day AFTER the chosen end date (already stretched in Week view)
#   view_by     -> "Hour", "Day", "Week", "Month" or "Year"
# The filter code itself is in ui.py -> sidebar_date_filter()
# ============================================================================
range_start, range_end, view_by = sidebar_date_filter(
    DATA_MIN, DATA_MAX, default_days=30, show_view_by=True
)

# get aggregate data for the main charts, plus row-level data for age bands.
start_utc, end_utc = local_range_to_utc(range_start, range_end)
summary_rows = fetch_spending_summary(start_utc, end_utc, view_by)
if not summary_rows:
    st.warning("No transactions found in this date range.")
    st.stop()

# prepare dataframe for student spending summary charts
summary = pd.DataFrame(summary_rows)
summary["period_start"] = pd.to_datetime(summary["period_start"])
for column in ("visits", "priced_transactions", "total_sales", "average_basket"):
    summary[column] = pd.to_numeric(summary[column], errors="raise")

df = load_age_data(start_utc, end_utc)
in_range = df[
    (df["datetime"] >= range_start) & (df["datetime"] < range_end)
].copy()
if not in_range.empty:
    in_range["period"] = period_start(in_range["datetime"], view_by)


# ============================================================================
# PREPARE AGGREGATE DATA FOR THE MAIN CHARTS
# ============================================================================

all_periods = all_periods_in_range(range_start, range_end, view_by)

counts = (
    summary.pivot(index="period_start", columns="gender", values="visits")
    .reindex(index=all_periods, columns=["Females", "Males", "Other"])
    .fillna(0)
)
chart_data = counts.astype("int64")

# Replace the index with the visible x-axis text 
# Every graph below re-uses this same index.
# sorted_labels() is imported from ui.py
chart_data.index = sorted_labels(all_periods, view_by, range_start, range_end)


# ============================================================================
# FREQUENCY OF VISITS GRAPH (BAR CHART)
# Metrics (Total / Females / Males) + side-by-side bar chart of visits per period
# ============================================================================
with chart_col:
    # --- Metrics: totals for the selected date range ---
    total_col, girls_col, males_col, other_col = st.columns(4)
    total_col.metric("Total visits", f"{int(chart_data.values.sum()):,}")
    girls_col.metric("Females", f"{int(chart_data['Females'].sum()):,}")
    males_col.metric("Males", f"{int(chart_data['Males'].sum()):,}")
    other_col.metric("Other", f"{int(chart_data['Other'].sum()):,}")

    # --- Bar chart: x = time (chosen in "View by"), y = number of transactions ---
    st.subheader("Frequency of visits")

    try:
        st.bar_chart(
            chart_data,                            # columns: Females, Males
            color=[GIRL_COLOR, BOY_COLOR, OTHER_COLOR],         # same order as the columns
            stack=False,                           # side by side, not stacked
            x_label=X_TITLE[view_by],              # X_TITLE is imported from ui.py
            y_label="Frequency of visits (number of transactions)",
            height=450,
        )
    except Exception as e:
        st.exception(e)

    # --- The numbers behind the bar chart ---
    with st.expander("Show chart data"):
        st.dataframe(chart_data, use_container_width=True)


# ============================================================================
# AVERAGE BASKET VALUE GRAPH (LINE GRAPH)
# One line for everyone (black), one for Females (red), one for Males (blue).
# Uses the same "in_range", "all_periods" and x-axis labels as the Frequency of visits Graph.
# ============================================================================

AVERAGE_COLOR = "#000000"         # line colour for the average of all students


with chart_col:
    # Heading first, so something always shows even if a step below fails
    st.subheader("Average basket value")

# perpare data for average basket value line graph, separated by gender
    try:
        avg_by_gender = (
            summary.pivot(
                index="period_start",
                columns="gender",
                values="average_basket",
            )
            .reindex(index=all_periods, columns=["Females", "Males", "Other"])
        )
        totals_by_period = summary.groupby("period_start").agg(
            total_sales=("total_sales", "sum"),
            priced_transactions=("priced_transactions", "sum"),
        )
        priced_by_period = totals_by_period["priced_transactions"]
        average_all = (
            totals_by_period["total_sales"]
            .div(priced_by_period.where(priced_by_period != 0))
            .reindex(all_periods)
        )

        avg_data = avg_by_gender.copy()
        avg_data.insert(0, "Average", average_all)
        avg_data = avg_data.fillna(0)

        # Same x-axis labels (and time order) as the bar chart
        avg_data.index = chart_data.index
        avg_data = avg_data.round(2)

        priced_count = int(summary["priced_transactions"].sum())
        if priced_count == 0:
            st.info("No transactions with a value in this date range.")
        else:
            # Line graph: x = time, y = average transaction value
            st.line_chart(
                avg_data,                  # columns: Average, Females, Males, Other
                color=[AVERAGE_COLOR, GIRL_COLOR, BOY_COLOR, OTHER_COLOR],  # same order as the columns
                x_label=X_TITLE[view_by],                                   # imported from ui.py
                y_label="Average basket value (transaction value)",
                height=450,
            )
            st.caption(
                f"Based on {priced_count:,} transactions with a value in the selected range."
            )

        # --- The numbers behind the line graph ---
        with st.expander("Show average basket value data"):
            st.dataframe(avg_data, use_container_width=True)
    except Exception as e:
        st.exception(e)


# ============================================================================
# AVERAGE BASKET VALUE (AGE) GRAPHS (TWO LINE GRAPHS: Females | Males)
# Same calendar filter, "View by" periods and x-axis labels as the graphs above.
# ============================================================================

# Age groups and their line colours
AGE_GROUPS = ["17-20", "21-25", "26-30"]
AGE_COLORS = ["#ff5757", "#1f5f99", "#6fbbdb"]


def age_group_of(age: pd.Series) -> pd.Series:
    """Put each age into 17-20, 21-25 or 26-30 (any other age becomes empty)."""
    return pd.cut(age, bins=[16, 20, 25, 30], labels=AGE_GROUPS)


with chart_col:
    # One heading above both graphs
    st.subheader("Average basket value (Age)")

    try:
        # Transactions that passed the filter, plus their value and the student's birthday
        by_age = in_range.dropna(subset=["value", "dob"]).copy()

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

        girls_lines, boys_lines = age_lines("Females"), age_lines("Males")

        girls_graph, boys_graph = st.columns(2)

        # --- Left graph: Females only ---
        with girls_graph:
            st.markdown("##### Females")
            if (in_groups["gender"] == "Females").any():
                st.line_chart(
                    girls_lines,                       # columns: 17-20, 21-25, 26-30
                    color=AGE_COLORS,                  # same order as the columns
                    x_label=X_TITLE[view_by],          # imported from ui.py
                    y_label="Average basket value (transaction value)",
                    height=400,
                )
            else:
                st.info("No Females aged 17-30 with a transaction in this date range.")

        # --- Right graph: Males only ---
        with boys_graph:
            st.markdown("##### Males")
            if (in_groups["gender"] == "Males").any():
                st.line_chart(
                    boys_lines,
                    color=AGE_COLORS,
                    x_label=X_TITLE[view_by],          # imported from ui.py
                    y_label="Average basket value (transaction value)",
                    height=400,
                )
            else:
                st.info("No Males aged 17-30 with a transaction in this date range.")

        st.caption(
            f"Based on {len(in_groups):,} transactions by students aged 17-30 "
            "(age on the day of the transaction). Transactions by other ages, or "
            "without a date of birth, are not shown."
        )

        # --- The numbers behind the two graphs ---
        with st.expander("Show average basket value (Age) data"):
            girls_table, boys_table = st.columns(2)
            girls_table.write("Females")
            girls_table.dataframe(girls_lines, use_container_width=True)
            boys_table.write("Males")
            boys_table.dataframe(boys_lines, use_container_width=True)
    except Exception as e:
        st.exception(e)


# ============================================================================
# DISCLAIMER (red "!" icon bottom right) - from ui.py
# ============================================================================
render_disclaimer()