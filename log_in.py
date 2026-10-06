from pathlib import Path

import streamlit as st
import string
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


#logged in check
if st.session_state.logged_in:
    st.stop()

#separate the page into two columns, left for accent image and right for login form
left_col, form_col = st.columns([1.7, 1], gap=None)

with left_col, st.container(key="login-accent"):
    st.html(
        """
        <div class="login-accent">
            <h1>Your pharmacy insights in one place</h1>
        </div>
        """
    )

with form_col, st.container(key="login-panel"):
        st.image(str(Path(__file__).parent / "assets" / "PPC Badge Logo.svg"), width=200)
        st.title("PPC Sign-In")
        st.caption("Sign in or create an account to continue.")

        #radio selector for login or sign up
        login_mode = st.radio("Choose Action:", ["Login", "Sign Up"], horizontal=True)

        if login_mode == "Sign Up":
            col1, col2 = st.columns(2)
            with col1:
                first_name = st.text_input("First Name:")
            with col2:
                last_name = st.text_input("Last Name:")
            username = st.text_input("Create Username:")
            phone = st.text_input("Phone Number:")

        email = st.text_input("Email:")
        if login_mode == "Sign Up":
            password = st.text_input("Password:", type="password", key="signup_password")
            password_repeat = st.text_input("Repeat Password:", type="password", key="signup_password_repeat")
        else:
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
                        st.switch_page("home.py")
                    #exception handling for login failure
                    except Exception as e:
                        st.error(f"Login failed: {e}")
                else:
                    st.warning("Please enter both email and password to log in.")

        #sign up button and logic for sign up
        #data inserted into connected supabase database
        #TODO: strengthen password requirements and validation (ex. minimum length, special characters, etc.)
        #TODO: handle case where user attempts to sign up with an email that is already registered
        elif login_mode == "Sign Up":
            if st.button("Sign Up", type="primary"):
                password_criteria = []
                #handle empty fields
                if not first_name.strip():
                    password_criteria.append("First name cannot be empty.")
                if not last_name.strip():
                    password_criteria.append("Last name cannot be empty.")
                if not username.strip():
                    password_criteria.append("Username cannot be empty.")
                if not email.strip():
                    password_criteria.append("Email cannot be empty.")

                #check if phone number is exactly 10 digits and contains only numbers
                phone_digits = phone.strip()
                if not phone_digits.isdigit() or len(phone_digits) != 10:
                    password_criteria.append("Phone number must be exactly 10 digits.")

                #handle empty password and password validation criteria
                if not password:
                    password_criteria.append("Password cannot be empty.")
                else:
                    if len(password) < 6:
                        password_criteria.append("Password must be at least 6 characters long.")
                    if not any(character.islower() for character in password):
                        password_criteria.append("Password must contain at least one lowercase letter.")
                    if not any(character.isupper() for character in password):
                        password_criteria.append("Password must contain at least one uppercase letter.")
                    if not any(character.isdigit() for character in password):
                        password_criteria.append("Password must contain at least one digit.")
                    if not any(character in string.punctuation for character in password):
                        password_criteria.append("Password must contain at least one special character.")

                #check if password and repeated password match
                if password != password_repeat:
                    password_criteria.append("Passwords must match. Please re-enter your password.")

                #display password criteria warnings
                if password_criteria:
                    st.warning("Please address the following issues before signing up:")
                    for error in password_criteria:
                        st.write(f"- {error}")

                else:
                    try:
                        #create a new user in the supabase auth system with the provided email and password, and store additional user data in the database
                        signup_response = supabase_auth.sign_up({
                            "email": email.strip(),
                            "password": password,
                            "options": {
                                "data": {
                                    "first_name": first_name.strip(),
                                    "last_name": last_name.strip(),
                                    "username": username.strip(),
                                    "phone": phone_digits,
                                }
                            },
                        })
                        #fallback for auto login failure
                        if signup_response.session is None:
                            st.success(
                                "Account created, but automatic login was unavailable. Please log in."
                            )
                        else:
                            #attempts to retrieve the user's profile from the database after successful sign up and automatic login
                            try:
                                user_profile = (
                                    conn.session_client()
                                    .table("users")
                                    .select("*") #grabs all columns from the users table
                                    .eq("user_id", signup_response.session.user.id) #match column with newly created user's id
                                    .single() #retrives a single row ONLY

                                    .execute()
                                )
                            except Exception as e:
                                st.error(f"Account created, but automatic login failed: {e}")
                            else:
                                st.session_state.logged_in = True
                                st.session_state.user_info = user_profile.data
                                st.session_state.signup_success_message = (
                                    f"Account created successfully. Welcome, "
                                    f"{user_profile.data['first_name']}!"
                                )
                                st.switch_page("home.py")
                    except Exception as e:
                        st.error(f"Sign up failed: {e}")
