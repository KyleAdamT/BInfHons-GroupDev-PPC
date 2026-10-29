"""pages/student_spending.py

Student Spending page.

Page layout (top to bottom):
    1. Metrics + bar chart       -> Frequency of visits Graph
    2. Line graph                -> Total sales Graph
    3. Two line graphs           -> Total sales by age (Females | Males)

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
    AVERAGE_COLOR,
    BOY_COLOR,
    CHART_PALETTE,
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
setup_page("PPC Ltd.")      # <- from ui.py
page_header("Student Spending")     # <- from ui.py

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
for column in ("visits", "priced_transactions", "total_sales"):
    summary[column] = pd.to_numeric(summary[column], errors="raise")

# prepare dataframe for age_summary rows, separated by gender
age_summary_rows = fetch_spending_age_summary(start_utc, end_utc, view_by)
age_summary = pd.DataFrame(
    age_summary_rows,
    columns=["period_start", "gender", "age_group", "total_sales", "visits"],
)
if not age_summary.empty:
    age_summary["period_start"] = pd.to_datetime(age_summary["period_start"])
    age_summary["total_sales"] = pd.to_numeric(
        age_summary["total_sales"], errors="raise"
    )
    age_summary["visits"] = pd.to_numeric(age_summary["visits"], errors="raise")

age_brackets = sorted(
    {str(group) for group in age_summary["age_group"].dropna()},
    key=lambda group: (
        0,
        int(group.split("-", 1)[0]),
    )
    if group.split("-", 1)[0].isdigit()
    else (1, group.casefold()),
)
age_colors = {
    group: CHART_PALETTE[index % len(CHART_PALETTE)]
    for index, group in enumerate(age_brackets)
}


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
# TOTAL SALES GRAPH (LINE GRAPH)
# One line for everyone (black), one for Females (red), one for Males (blue).
# Uses the same summary rows, all_periods and x-axis labels as the frequency graph.
# ============================================================================

SALES_COLOR = "#000000"         # line colour for the total of all students


def format_sales(value) -> str:
    """Format a sales total for a metric block."""
    return "-" if pd.isna(value) else f"R{value:,.2f}"


with chart_col:
    # Heading first, so something always shows even if a step below fails
    graph_header("Total sales", "total_sales")

    try:
        gender_sales = summary.groupby("gender")["total_sales"].sum()
        total_priced = int(summary["priced_transactions"].sum())

        def gender_sales_total(gender: str):
            if gender not in gender_sales.index:
                return float("nan")
            return gender_sales.loc[gender]

        overall_col, f_col, m_col, o_col = st.columns(4)
        total_sales = summary["total_sales"].sum()
        for col, metric_id, label, value in (
            (overall_col, "total-sales-total", "Total sales", format_sales(total_sales)),
            (f_col, "total-sales-females", "Females", format_sales(gender_sales_total("Females"))),
            (m_col, "total-sales-males", "Males", format_sales(gender_sales_total("Males"))),
            (o_col, "total-sales-other", "Other", format_sales(gender_sales_total("Other"))),
        ):
            with col:
                with metric_container(metric_id):
                    st.metric(label, value)

        # Total sales per period: Females, Males and everyone together.
        sales_by_gender = (
            summary.pivot(
                index="period_start",
                columns="gender",
                values="total_sales",
            )
            .reindex(index=all_periods, columns=["Females", "Males", "Other"])
        )
        sales_by_period = summary.groupby("period_start")["total_sales"].sum()
        sales_all = sales_by_period.reindex(all_periods)

        sales_data = sales_by_gender.copy()
        sales_data.insert(0, "Total sales", sales_all)
        sales_data = sales_data.fillna(0)

        # Same x-axis labels (and time order) as the bar chart
        sales_data.index = chart_data.index
        sales_data = sales_data.round(2)

        if total_priced == 0:
            st.info("No transactions with a value in this date range.")
        else:
            # Line graph: x = time, y = total sales
            with chart_container("total-sales"):
                st.line_chart(
                    sales_data,                # columns: Total sales, Females, Males, Other
                    color=[SALES_COLOR, GIRL_COLOR, BOY_COLOR, OTHER_COLOR],  # same order as the columns
                    x_label=X_TITLE[view_by],
                    y_label="Total sales (transaction value)",
                    height=450,
                )
            st.caption(
                f"Total sales from {total_priced:,} transactions with a value in the selected range."
            )

        # --- The numbers behind the line graph ---
        with st.expander("Show total sales data"):
            st.dataframe(sales_data, use_container_width=True)
    except Exception as e:
        st.exception(e)


# ============================================================================
# TOTAL SALES (AGE) GRAPHS (TWO LINE GRAPHS: Females | Males)
# ============================================================================

st.markdown(
    """
    <style>
    div[class*="st-key-chart-card-metric-"] [data-testid="stMetricValue"],
    div[class*="st-key-chart-card-metric-"] [data-testid="stMetricValue"] div {
        font-size: 1.35rem !important;
        line-height: 1.2 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with chart_col:
    try:
        # Prepare total sales by age group, separated by gender.
        def age_lines(gender: str) -> pd.DataFrame:
            rows = age_summary[age_summary["gender"] == gender]
            lines = rows.pivot(
                index="period_start",
                columns="age_group",
                values="total_sales",
            )
            lines = lines.reindex(index=all_periods, columns=age_brackets).fillna(0)
            lines.index = chart_data.index             # same x-axis labels as above
            return lines.round(2)

        def age_metrics(gender: str) -> None:
            """One metric per age group: total sales over the selected range."""
            rows = age_summary[age_summary["gender"] == gender]
            for col, group in zip(st.columns(len(age_brackets)), age_brackets):
                group_rows = rows[rows["age_group"] == group]
                sales = (
                    group_rows["total_sales"].sum()
                    if not group_rows.empty
                    else float("nan")
                )
                with col:
                    with metric_container(f"{gender.lower()}-age-{group}"):
                        st.metric(f"Age {group}", format_sales(sales))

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
            graph_header("Females", "sales_age_females")
            if female_visits:
                age_metrics("Females")
                with chart_container("sales_age_females"):
                    st.line_chart(
                        girls_lines,
                        color=[age_colors[group] for group in girls_lines.columns],
                        x_label=X_TITLE[view_by],          # imported from ui.py
                        y_label="Total sales (transaction value)",
                        height=400,
                    )
            else:
                st.info("No female age-bracket transactions in this date range.")

        # --- Right graph: Males only ---
        with boys_graph:
            graph_header("Males", "sales_age_males")
            if male_visits:
                age_metrics("Males")
                with chart_container("sales_age_males"):
                    st.line_chart(
                        boys_lines,
                        color=[age_colors[group] for group in boys_lines.columns],
                        x_label=X_TITLE[view_by],          # imported from ui.py
                        y_label="Total sales (transaction value)",
                        height=400,
                    )
            else:
                st.info("No male age-bracket transactions in this date range.")

        st.caption(
            f"Based on {age_visit_count:,} transactions in the age brackets returned "
            "for this dataset (age on the day of the transaction)."
        )

        # --- Sales totals for the selected range, split by age and gender ---
        sales_by_age_gender = (
            age_summary.groupby(["age_group", "gender"])["total_sales"]
            .sum()
            .unstack("gender")
            .reindex(index=age_brackets, columns=["Females", "Males"])
            .fillna(0)
        )
        sales_by_age_gender["Total"] = sales_by_age_gender.sum(axis=1)
        sales_by_age_gender.index.name = "Age group"
        with st.expander("Show total sales by age and gender"):
            st.dataframe(sales_by_age_gender.round(2), use_container_width=True)
    except Exception as e:
        st.exception(e)


# ============================================================================
# DISCLAIMER - from ui.py
# ============================================================================
render_disclaimer()