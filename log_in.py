import streamlit as st
from st_supabase_connection import SupabaseConnection

# initialise supabase connection
conn = st.connection("supabase_connection", type=SupabaseConnection)

# initialise individual auth session for user
supabase_auth = conn.session_client().auth

st.title("PPC Sign-In")

st.info("Welcome to the PPC Sign-In page. Please enter your credentials below.", icon="ℹ️")

#radio selector for login or sign up
login_mode = st.radio("Choose Action:", ["Login", "Sign Up"], horizontal=True)

if login_mode == "Sign Up":
    username = st.text_input("Create Username:")

password = st.text_input("Enter Password:", type="password")
email = st.text_input("Enter Email:")
    
if login_mode == "Login":
    st.button("Login", type="primary")

if login_mode == "Sign Up":
    st.button("Sign Up", type="primary")