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

# apply pharmacy scope to queries based on the user's role and vendor assignment
def _apply_pharmacy_scope(query):
    profile = get_user_profile()

    if profile["role"] == "superuser":
        vendor_id = st.session_state.get("selected_vendor_id")
    else:
        vendor_id = profile.get("vendor_id")
        if vendor_id is None:
            st.error("Your account is not assigned to a pharmacy.")
            st.stop()

    # none means a superuser has selected the "All pharmacies" option
    if vendor_id is not None:
        query = query.eq("vendor_id", vendor_id)

    return query


def _fetch_all_rows(
    table: str,
    columns: str,
    order_by: list[str],
    page_size: int = 500,
) -> list[dict]:
    #fetch all visible rows
    client = get_user_client()
    rows: list[dict] = []
    offset = 0

    # oop through pages of results until  all rows are fetched
    while True:
        query = client.table(table).select(columns)
        query = _apply_pharmacy_scope(query)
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
def fetch_transactions(columns: str) -> list[dict]:
    return _fetch_all_rows("transactions", columns, ["transaction_id"])


# fetch student insight rows under the user's pharmacy scope.
def fetch_student_insights(columns: str) -> list[dict]:
    return _fetch_all_rows(
        "pharmacy_student_insights",
        columns,
        ["vendor_id", "student_id", "gender", "dob"],
    )