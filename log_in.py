import streamlit as st
from st_supabase_connection import SupabaseConnection

# initialise supabase connection
conn = st.connection("supabase_connection", type=SupabaseConnection)

# initialise individual auth session for user
supabase_auth = conn.session_client().auth

st.title("PPC Sign-In")

#radio selector for login or sign up
login_mode = st.radio("Choose Action:", ["Login", "Sign Up"], horizontal=True)

if login_mode == "Sign Up":
        username = st.text_input("Create Username")
        password = st.text_input("Create Password", type="password")