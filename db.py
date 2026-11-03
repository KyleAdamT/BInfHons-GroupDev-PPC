from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st
from st_supabase_connection import SupabaseConnection

# Initialize the global connection
connection = st.connection(
    "supabase_connection",
    type=SupabaseConnection,
)

#prepare user profile data for use in the app, check if user is logged in and has a valid role
def get_user_profile() -> dict:
    profile = st.session_state.get("user_info")

    if not st.session_state.get("logged_in") or not profile:
        st.error("Please log in to access this data.")
        st.stop()

    if profile.get("role") not in {"superuser", "manager", "employee"}:
        st.error("Your account does not have an allowed role.")
        st.stop()

    return profile


def get_user_client():
    # confirm that session_client() retains the signed-in user's auth session
    # when called from other Streamlit pages and on later reruns.
    connection = st.connection(
        "supabase_connection",
        type=SupabaseConnection,
    )
    return connection.session_client()


def _pharmacy_name(vendor_id: int | str | None, vendors: dict) -> str:
    if vendor_id is None:
        return "Not assigned"
    return vendors.get(vendor_id, f"Pharmacy {vendor_id}")


# apply pharmacy scope to queries based on the user's role and vendor assignment
def _apply_pharmacy_scope(query):
    vendor_id = st.session_state.get("selected_vendor_id")
    group_id = st.session_state.get("selected_group_id")

    if vendor_id is not None:
        query = query.eq("vendor_id", vendor_id)
    elif group_id is not None:
        vendor_ids = _get_group_vendor_ids(group_id)
        if not vendor_ids:
            st.error("No branches are assigned to your franchise.")
            st.stop()
        query = query.in_("vendor_id", vendor_ids)
    elif get_user_profile().get("role") != "superuser":
        st.error("Your account is not assigned to a pharmacy.")
        st.stop()

    return query


def _get_group_vendor_ids(group_id: str) -> list[str]:
    response = (
        get_user_client()
        .table("vendor_group_members")
        .select("vendor_id")
        .eq("group_id", group_id)
        .execute()
    )
    if response.data is None:
        raise RuntimeError("Supabase returned no franchise branch data.")
    return [row["vendor_id"] for row in response.data]


def _local_date(value: str):
    timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return timestamp.astimezone(ZoneInfo("Africa/Johannesburg")).date()


# retrieve and return the earliest and latest transaction dates for the current user's pharmacy scope
# avoids having to retrieve all transaction data unnecessarily, saving on performance
def get_transaction_date_bounds():
    client = get_user_client()

    earliest_query = client.table("transactions").select("tx_datetime")
    earliest = (
        _apply_pharmacy_scope(earliest_query)
        .order("tx_datetime")
        .limit(1)
        .execute()
        .data
    )

    latest_query = client.table("transactions").select("tx_datetime")
    latest = (
        _apply_pharmacy_scope(latest_query)
        .order("tx_datetime", desc=True)
        .limit(1)
        .execute()
        .data
    )

    if not earliest or not latest:
        return None, None

    return (
        _local_date(earliest[0]["tx_datetime"]),
        _local_date(latest[0]["tx_datetime"]),
    )


def _fetch_all_rows(
    table: str,
    columns: str,
    order_by: list[str],
    page_size: int = 500,
    start_utc: str | None = None,
    end_utc: str | None = None,
) -> list[dict]:
    #fetch all visible rows
    if (start_utc is None) != (end_utc is None):
        raise ValueError("Both start_utc and end_utc must be provided together.")

    client = get_user_client()
    rows: list[dict] = []
    offset = 0

    # oop through pages of results until  all rows are fetched
    while True:
        query = client.table(table).select(columns)
        query = _apply_pharmacy_scope(query)
        if start_utc is not None and end_utc is not None:
            query = query.gte("tx_datetime", start_utc).lt("tx_datetime", end_utc)
        for column in order_by:
            query = query.order(column)

        response = query.range(offset, offset + page_size - 1).execute()
        page = response.data
        #raise error if the table or view does not exist, or if the usre has no access to it
        if page is None:
            raise RuntimeError(f"Supabase returned no data for table or view '{table}'.")

        # append the current page of rows to the list
        rows.extend(page)
        if len(page) < page_size:
            return rows

        offset += page_size


# fetch transaction rows under the user's pharmacy scope.
def fetch_transactions(
    columns: str,
    start_utc: str | None = None,
    end_utc: str | None = None,
) -> list[dict]:
    return _fetch_all_rows(
        "transactions",
        columns,
        ["id"],
        start_utc=start_utc,
        end_utc=end_utc,
    )


# calls spending_summary function from supabase
# returns spending summary data for current user pharamacy scope, for given data range and datetime
def fetch_spending_summary(
    start_utc: str,
    end_utc: str,
    granularity: str,
) -> list[dict]:
    return _fetch_scoped_summary(
        "spending_summary",
        start_utc,
        end_utc,
        {"p_granularity": granularity.lower()},
    )


# grab summary data for age-based spending analysis, scoped to the current user's pharmacy and given date range and granularity
def fetch_spending_age_summary(
    start_utc: str,
    end_utc: str,
    granularity: str,
) -> list[dict]:
    return _fetch_scoped_summary(
        "spending_age_summary",
        start_utc,
        end_utc,
        {"p_granularity": granularity.lower()},
    )


def _fetch_scoped_summary(
    function_name: str,
    start_utc: str,
    end_utc: str,
    parameters: dict,
) -> list[dict]:
    profile = get_user_profile()
    vendor_id = st.session_state.get("selected_vendor_id")
    group_id = st.session_state.get("selected_group_id")
    if vendor_id is None and group_id is None and profile["role"] != "superuser":
        st.error("Your account is not assigned to a pharmacy.")
        st.stop()

    rpc_parameters = {
        "p_start": start_utc,
        "p_end": end_utc,
        "p_vendor_id": vendor_id,
        "p_group_id": group_id,
        **parameters,
    }
    response = get_user_client().rpc(function_name, rpc_parameters).execute()
    if response.data is None:
        raise RuntimeError(f"Supabase returned no data from '{function_name}'.")
    return response.data


def fetch_promotion_summary(
    start_utc: str,
    end_utc: str,
    granularity: str,
    step: int,
    discount_is_fraction: bool,
) -> list[dict]:
    return _fetch_scoped_summary(
        "promotion_summary",
        start_utc,
        end_utc,
        {
            "p_granularity": granularity.lower(),
            "p_step": step,
            "p_discount_is_fraction": discount_is_fraction,
        },
    )


def fetch_demand_summary(
    start_utc: str,
    end_utc: str,
    heat_view: str,
) -> list[dict]:
    return _fetch_scoped_summary(
        "demand_summary",
        start_utc,
        end_utc,
        {"p_heat_view": heat_view},
    )


# fetch student insight rows under the user's pharmacy scope.
def fetch_student_insights(columns: str) -> list[dict]:
    return _fetch_all_rows(
        "pharmacy_student_insights",
        columns,
        ["vendor_id", "student_id", "gender", "dob"],
    )


def fetch_calendar_events() -> list[dict]:
    client = get_user_client()
    rows: list[dict] = []
    offset = 0
    page_size = 500

    while True:
        response = (
            client.table("CALENDAR_EVENT")
            .select("event_type,name,start_date,end_date")
            .order("start_date")
            .range(offset, offset + page_size - 1)
            .execute()
        )
        page = response.data
        if page is None:
            raise RuntimeError("Supabase returned no data for table 'CALENDAR_EVENT'.")

        rows.extend(page)
        if len(page) < page_size:
            return rows

        offset += page_size