import streamlit as st
from st_supabase_connection import SupabaseConnection

# initialise supabase connection
conn = st.connection("supabase_connection", type=SupabaseConnection)

# initialise individual auth session for user
supabase_auth = conn.session_client().auth

# initialise the user's session state variables
# set as false initially, will be set to true if login is successful
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_info" not in st.session_state:
    st.session_state.user_info = None



#radio selector for login or sign up

if not st.session_state.logged_in:
    st.title("PPC Sign-In")
    st.info("Welcome to the PPC Sign-In page. Please enter your credentials below.", icon="ℹ️")

    login_mode = st.radio("Choose Action:", ["Login", "Sign Up"], horizontal=True)

    if login_mode == "Sign Up":
        col1, col2 = st.columns(2)
        with col1:
            first_name = st.text_input("First Name:")
        with col2:
            last_name = st.text_input("Last Name:")
        username = st.text_input("Create Username:")
        phone = st.text_input("Enter Phone Number:")
        
    email = st.text_input("Email:")
    password = st.text_input("Password:", type="password")

    #login button and logic for login
    #references supabase auth to verify user credentials and retrieve user profile from the database
    if login_mode == "Login":
        if st.button("Log In", type="primary"):
            if email and password:
                try:
                    session = supabase_auth.sign_in_with_password({"email": email, "password": password})
                    user_profile = conn.session_client().table("users").select("*").eq("user_id", session.user.id).single().execute()
                    st.session_state.logged_in = True
                    st.session_state.user_info = user_profile.data
                    st.success(f"Welcome back, {user_profile.data['first_name']}!")
                    st.rerun()
                #exception handling for login failure    
                except Exception as e:
                    st.error(f"Login failed: {e}")
            else:
                st.warning("Please enter both email and password to log in.")

    if login_mode == "Sign Up":
        st.button("Sign Up", type="primary")