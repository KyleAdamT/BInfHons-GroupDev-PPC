import streamlit as st

from st_supabase_connection import SupabaseConnection
from st_supabase_connection import execute_query


connection = st.connection(
    "supabase_connection",
    type=SupabaseConnection,
)


ppc_students = execute_query(
    connection.table("students").select("*"),
    ttl="5m",
)
ppc_vendors = execute_query(
    connection.table("vendors").select("*"),
    ttl="5m",
)
ppc_transactions = execute_query(
    connection.table("transactions").select("*"),
    ttl="5m",
)
ppc_vendor_type = execute_query(
    connection.table("vendor_type").select("*"),
    ttl="5m",
)

#display db tables as dataframes, verifies that the connection is working
st.dataframe(ppc_students.data)
st.dataframe(ppc_vendors.data)
st.dataframe(ppc_transactions.data)
st.dataframe(ppc_vendor_type.data)