import streamlit as st

from st_supabase_connection import SupabaseConnection
from st_supabase_connection import execute_query
from db import PPC_STUDENTS, PPC_VENDORS, PPC_TRANSACTIONS, PPC_VENDOR_TYPES


connection = st.connection(
    "supabase_connection",
    type=SupabaseConnection,
)

#display db tables as dataframes, verifies that the connection is working
st.dataframe(PPC_STUDENTS.data)
st.dataframe(PPC_VENDORS.data)
st.dataframe(PPC_TRANSACTIONS.data)
st.dataframe(PPC_VENDOR_TYPES.data)