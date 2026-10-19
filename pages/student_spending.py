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
    fetch_spending_age_summary,
    fetch_spending_summary,
    get_transaction_date_bounds,
)


# ============================================================================
# >>> IMPORTS FROM ui.py <<<
#   setup_page            -> page config, theme and login check
#   render_disclaimer     -> red "!" icon bottom right
#   sidebar_date_filter   -> the sidebar: calendar + "View by" radio
#   X_TITLE               -> text under the x-axis for each "View by" option
#   all_periods_in_range  -> one slot for every period in the range (gaps show as 0)
#   sorted_labels         -> x-axis text + invisible prefix so bars stay in time order
# ============================================================================
from ui import (
    AGE_COLORS,
    AGE_GROUPS,
    AVERAGE_COLOR,
    BOY_COLOR,
    GIRL_COLOR,
    OTHER_COLOR,
    X_TITLE,
    all_periods_in_range,
    chart_container,
    graph_header,
    metric_container,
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

# Get aggregated data for the main charts and age-band charts.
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

# prepare dataframe for age_summary rows, separated by gender
age_summary_rows = fetch_spending_age_summary(start_utc, end_utc, view_by)
age_summary = pd.DataFrame(
    age_summary_rows,
    columns=["period_start", "gender", "age_group", "average_basket", "visits"],
)
if not age_summary.empty:
    age_summary["period_start"] = pd.to_datetime(age_summary["period_start"])
    age_summary["average_basket"] = pd.to_numeric(
        age_summary["average_basket"], errors="raise"
    )
    age_summary["visits"] = pd.to_numeric(age_summary["visits"], errors="raise")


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
    # Bar chart: x = time (chosen in "View by"), y = number of transactions
    graph_header("Frequency of visits", "visits")

    # Metrics: totals for the selected date range
    total_col, girls_col, males_col, other_col = st.columns(4)
    for col, metric_id, label, value in (
        (total_col, "visits-total", "Total visits", f"{int(chart_data.values.sum()):,}"),
        (girls_col, "visits-females", "Females", f"{int(chart_data['Females'].sum()):,}"),
        (males_col, "visits-males", "Males", f"{int(chart_data['Males'].sum()):,}"),
        (other_col, "visits-other", "Other", f"{int(chart_data['Other'].sum()):,}"),
    ):
        with col:
            with metric_container(metric_id):
                st.metric(label, value)

    try:
        with chart_container("visits"):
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
# Uses the same summary rows, all_periods and x-axis labels as the frequency graph.
# ============================================================================

AVERAGE_COLOR = "#000000"         # line colour for the average of all students
def format_avg(value) -> str:
    """Format an average for a metric block ('-' when there are no transactions)."""
    return "-" if pd.isna(value) else f"R{value:,.2f}"

with chart_col:
    # Heading first, so something always shows even if a step below fails
    graph_header("Average basket value", "avg_basket")

# perpare data for average basket value line graph, separated by gender
    try:
        gender_totals = summary.groupby("gender")[
            ["total_sales", "priced_transactions"]
        ].sum()
        total_priced = int(summary["priced_transactions"].sum())
        total_sales = summary["total_sales"].sum()

        def gender_average(gender: str):
            if gender not in gender_totals.index:
                return float("nan")
            priced_transactions = gender_totals.loc[gender, "priced_transactions"]
            if not priced_transactions:
                return float("nan")
            return (
                gender_totals.loc[gender, "total_sales"] / priced_transactions
            )

        overall_col, f_col, m_col, o_col = st.columns(4)
        overall_average = total_sales / total_priced if total_priced else float("nan")
        for col, metric_id, label, value in (
            (overall_col, "average-basket-total", "Average", format_avg(overall_average)),
            (f_col, "average-basket-females", "Females", format_avg(gender_average("Females"))),
            (m_col, "average-basket-males", "Males", format_avg(gender_average("Males"))),
            (o_col, "average-basket-other", "Other", format_avg(gender_average("Other"))),
        ):
            with col:
                with metric_container(metric_id):
                    st.metric(label, value)

        # Average basket value per period: Females, Males and everyone together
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
            with chart_container("average-basket"):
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
# ============================================================================

with chart_col:
    # One heading above both graphs
    graph_header("Males", "avg_basket_age_males", small=True)

    try:
        # prepare visualisation for the average basket value by age group, separated by gender
        def age_lines(gender: str) -> pd.DataFrame:
            rows = age_summary[age_summary["gender"] == gender]
            lines = rows.pivot(
                index="period_start",
                columns="age_group",
                values="average_basket",
            )
            lines = lines.reindex(index=all_periods, columns=AGE_GROUPS).fillna(0)
            lines.index = chart_data.index             # same x-axis labels as above
            return lines.round(2)

        def age_metrics(gender: str) -> None:
            """One metric per age group: average basket value over the selected range."""
            rows = age_summary[age_summary["gender"] == gender]
            for col, group in zip(st.columns(len(AGE_GROUPS)), AGE_GROUPS):
                group_rows = rows[rows["age_group"] == group].dropna(
                    subset=["average_basket"]
                )
                weight = group_rows["visits"].sum()
                average = (
                    (group_rows["average_basket"] * group_rows["visits"]).sum()
                    / weight
                    if weight
                    else float("nan")
                )
                with col:
                    with metric_container(f"{gender.lower()}-age-{group}"):
                        st.metric(f"Age {group}", format_avg(average))

        girls_lines, boys_lines = age_lines("Females"), age_lines("Males")
        female_visits = int(
            age_summary.loc[age_summary["gender"] == "Females", "visits"].sum()
        )
        male_visits = int(
            age_summary.loc[age_summary["gender"] == "Males", "visits"].sum()
        )
        age_visit_count = female_visits + male_visits

        girls_graph, _spacer, boys_graph = st.columns([10, 1, 10])

        # --- Left graph: Females only ---
        with girls_graph:
            st.markdown("##### Females")
            if female_visits:
                age_metrics("Females")
                with chart_container("female-age-basket"):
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
            if male_visits:
                age_metrics("Males")
                with chart_container("male-age-basket"):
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
            f"Based on {age_visit_count:,} transactions by students aged 17-30 "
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
# DISCLAIMER - from ui.py
# ============================================================================
render_disclaimer()