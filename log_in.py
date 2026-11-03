import string

import streamlit as st
from st_supabase_connection import SupabaseConnection

from login_ui import (
    apply_login_style,
    render_tagline,
    render_logo,
    render_login_disclaimer,
)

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
# which form the panel shows: "login" or "signup"
if "auth_mode" not in st.session_state:
    st.session_state.auth_mode = "login"


def do_login(login_identifier: str, password: str) -> None:
    """Verify credentials, fetch + validate the profile, then go to home."""
    login_identifier = login_identifier.strip()
    if not (login_identifier and password):
        st.warning("Please enter both your email or username and password to log in.")
        return
    try:
        email = login_identifier
        if "@" not in login_identifier:
            username_result = (
                conn.session_client()
                .rpc(
                    "get_login_email_by_username",
                    {"p_username": login_identifier},
                )
                .execute()
            )
            if not username_result.data:
                raise ValueError("No account was found for that username.")
            email = username_result.data[0]["email"]

        auth_session = supabase_auth.sign_in_with_password(
            {"email": email, "password": password}
        )

        # identifies this person resides in public.users table.
        auth_user_id = auth_session.user.id

        profile_result = (
            conn.session_client()
            .table("users")
            .select(
                "user_id, first_name, last_name, username, "
                "email, phone, role, vendor_id, group_id"
            )
            .eq("user_id", auth_user_id)
            .single()
            .execute()
        )

        profile = profile_result.data
        # role validation to ensure only users with allowed roles can log in
        if profile["role"] not in {"superuser", "manager", "employee"}:
            raise ValueError("This account does not have an allowed role.")

        if profile["role"] in {"manager", "employee"} and profile["vendor_id"] is None:
            raise ValueError("This account is not assigned to a pharmacy.")

        # set logged-in state only after the profile is fetched and validated.
        st.session_state.logged_in = True
        st.session_state.auth_user_id = auth_user_id
        st.session_state.user_info = profile
        st.switch_page("home.py")

    except Exception as e:
        # if the auth succeeded but the profile was missing or invalid,
        # don't leave this app session marked as logged in.
        st.session_state.logged_in = False
        st.session_state.auth_user_id = None
        st.session_state.user_info = None
        st.error(f"Login failed: {e}")


def do_signup(first_name, last_name, username, phone, email, password, password_repeat) -> None:
    """Validate the sign-up form, create the account, then go to home."""
    problems = []
    # handle empty fields
    if not first_name.strip():
        problems.append("First name cannot be empty.")
    if not last_name.strip():
        problems.append("Last name cannot be empty.")
    if not username.strip():
        problems.append("Username cannot be empty.")
    if not email.strip():
        problems.append("Email cannot be empty.")

    # check if phone number is exactly 10 digits and contains only numbers
    phone_digits = phone.strip()
    if not phone_digits.isdigit() or len(phone_digits) != 10:
        problems.append("Phone number must be exactly 10 digits.")

    # handle empty password and password validation criteria
    if not password:
        problems.append("Password cannot be empty.")
    else:
        if len(password) < 6:
            problems.append("Password must be at least 6 characters long.")
        if not any(c.islower() for c in password):
            problems.append("Password must contain at least one lowercase letter.")
        if not any(c.isupper() for c in password):
            problems.append("Password must contain at least one uppercase letter.")
        if not any(c.isdigit() for c in password):
            problems.append("Password must contain at least one digit.")
        if not any(c in string.punctuation for c in password):
            problems.append("Password must contain at least one special character.")

    # check if password and repeated password match
    if password != password_repeat:
        problems.append("Passwords must match. Please re-enter your password.")

    if problems:
        st.warning("Please address the following issues before signing up:")
        for p in problems:
            st.write(f"- {p}")
        return

    try:
        # create a new user in the supabase auth system, and store additional user data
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
        # fallback for auto login failure
        if signup_response.session is None:
            st.success("Account created, but automatic login was unavailable. Please log in.")
            return

        try:
            user_profile = (
                conn.session_client()
                .table("users")
                .select("*")
                .eq("user_id", signup_response.session.user.id)
                .single()
                .execute()
            )
        except Exception as e:
            st.error(f"Account created, but automatic login failed: {e}")
            return

        st.session_state.logged_in = True
        st.session_state.user_info = user_profile.data
        st.session_state.signup_success_message = (
            f"Account created successfully. Welcome, {user_profile.data['first_name']}!"
        )
        st.switch_page("home.py")
    except Exception as e:
        if "23505" in str(e) and "username" in str(e).lower():
            st.error("That username already exists. Please choose another username.")
        else:
            st.error(f"Sign up failed: {e}")


# ---------------------------------------------------------------- PAGE
if not st.session_state.logged_in:
    # ensure stale sessions from reopening the sign-up form while its entry point is hidden. it should not be accessible now
    st.session_state.auth_mode = "login"
    apply_login_style()      # blue background + right-hand panel
    render_tagline()         # "Your pharmacy insights in one place"
    render_login_disclaimer()  # always visible, bottom of the panel
    render_logo()            # logo at the top of the panel

    #reserved spot above form for error/warning messages
    message_area = st.container()

    #log in form
    if st.session_state.auth_mode == "login":
        with st.form("login_form", enter_to_submit=True):
            login_identifier = st.text_input(
                "Email or username", key="login_identifier"
            )
            password = st.text_input("Password", type="password", key="login_password")

            login_clicked = st.form_submit_button(
                "Log In", type="primary", width="stretch"
            )

        if login_clicked:
            with message_area:
                do_login(login_identifier, password)

    else:  # sign up form
        col1, col2 = st.columns(2)
        with col1:
            first_name = st.text_input("First Name", key="su_first")
        with col2:
            last_name = st.text_input("Last Name", key="su_last")
        username = st.text_input("Create Username", key="su_username")
        phone = st.text_input("Phone Number", key="su_phone")
        email = st.text_input("Email", key="su_email")
        password = st.text_input("Password", type="password", key="su_password")
        password_repeat = st.text_input("Repeat Password", type="password", key="su_password_repeat")

        col_create, col_back = st.columns(2)
        with col_create:
            create_clicked = st.button("Sign Up", type="primary", width="stretch")
        with col_back:
            if st.button("Back", width="stretch"):
                st.session_state.auth_mode = "login"
                st.rerun()

        if create_clicked:
            with  message_area:
                do_signup(first_name, last_name, username, phone, email, password, password_repeat)