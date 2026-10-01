import streamlit as st
from st_supabase_connection import SupabaseConnection, execute_query

# Initialize the global connection
connection = st.connection(
    "supabase_connection",
    type=SupabaseConnection,
)

# Fetch and store data directly into global variables
PPC_STUDENTS = execute_query(
    connection.table("students").select("*"),
    ttl="5m",
)

PPC_VENDORS = execute_query(
    connection.table("vendors").select("*"),
    ttl="5m",
)

PPC_TRANSACTIONS = execute_query(
    connection.table("transactions").select("*"),
    ttl="5m",
)

PPC_VENDOR_TYPES = execute_query(
    connection.table("vendor_type").select("*"),
    ttl="5m",
)

PPC_USERS = execute_query(
    connection.table("users").select("*"),
    ttl="5m",
)
