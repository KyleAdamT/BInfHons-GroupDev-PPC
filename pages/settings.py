#TODO admin version of settings page, inc. adding managers, users under managers and filteres manager/user views

import string

import streamlit as st

from db import get_user_client
from ui import page_header, render_disclaimer, setup_page

# password strength handling, based on initial implementation on old sign-up page
def _validate_password(password: str, password_repeat: str) -> list[str]:
    problems = []
    if len(password) < 6:
        problems.append("Password must be at least 6 characters long.")
    if not any(character.islower() for character in password):
        problems.append("Password must contain at least one lowercase letter.")
    if not any(character.isupper() for character in password):
        problems.append("Password must contain at least one uppercase letter.")
    if not any(character.isdigit() for character in password):
        problems.append("Password must contain at least one digit.")
    if not any(character in string.punctuation for character in password):
        problems.append("Password must contain at least one special character.")
    if password != password_repeat:
        problems.append("Passwords must match.")
    return problems

# allow user to change password, calls password_handling to ensure strong password
def _render_password_settings() -> None:
    st.subheader("Change your password")
    st.caption(
        "Choose a password that is at least 6 characters and includes an "
        "uppercase letter, lowercase letter, number, and symbol."
    )

    with st.form("change_own_password"):
        current_password = st.text_input("Current password", type="password")
        password = st.text_input("New password", type="password")
        password_repeat = st.text_input("Confirm new password", type="password")
        submitted = st.form_submit_button("Update password", type="primary")

    if not submitted:
        return

    if not current_password:
        st.warning("Enter your current password to continue.")
        return

    problems = _validate_password(password, password_repeat)
    if problems:
        for problem in problems:
            st.warning(problem)
        return

    try:
        get_user_client().auth.update_user(
            {"current_password": current_password, "password": password}
        )
    except Exception as error:
        st.error(f"Password update failed: {error}")
        return

    st.success("Your password has been updated.")


# add a new user. this user exists underneath the current logged-in manager in the hiearchy
def _render_add_user() -> None:
    st.subheader("Add a user")
    st.caption("Create an employee account for your pharmacy.")
    st.info(
        "Set a temporary initial password and share it with the employee "
        "through a secure channel. They can change it after signing in."
    )

    with st.form("manager_add_user", clear_on_submit=True):
        first_name, last_name = st.columns(2)
        with first_name:
            first_name_value = st.text_input("First name")
        with last_name:
            last_name_value = st.text_input("Last name")
        username = st.text_input("Username")
        phone = st.text_input("Phone number")
        email = st.text_input("Email")
        initial_password = st.text_input("Initial password", type="password")
        password_repeat = st.text_input("Confirm initial password", type="password")
        submitted = st.form_submit_button("Create user", type="primary")

    if not submitted:
        return

    user_details = {
        "first_name": first_name_value.strip(),
        "last_name": last_name_value.strip(),
        "username": username.strip(),
        "phone": phone.strip(),
        "email": email.strip().lower(),
    }
    required_fields = ("first_name", "last_name", "username", "email")
    if any(not user_details[field] for field in required_fields):
        st.warning("Please complete first name, last name, username, and email.")
        return
    if "@" not in user_details["email"]:
        st.warning("Enter a valid email address.")
        return

    password_problems = _validate_password(initial_password, password_repeat)
    if password_problems:
        for problem in password_problems:
            st.warning(problem)
        return

    user_details["password"] = initial_password

    try:
        response = get_user_client().functions.invoke(
            "manager-create-user",
            {"body": user_details, "responseType": "json"},
        )
    except Exception as error:
        status = getattr(error, "status", None)
        if status is not None:
            st.error(f"Could not create the user (HTTP {status}): {error}")
        else:
            st.error(f"Could not create the user: {error}")
        return

    message = response.get("message") if isinstance(response, dict) else None
    if message == "User created.":
        st.success("User added successfully.")
    else:
        st.error("The function did not confirm that the user was created.")

# grabs data of all users underneath logged-in manager
def _get_managed_users(vendor_id: int | str) -> list[dict]:
    response = (
        get_user_client()
        .table("users")
        .select("user_id, first_name, last_name, username, email, phone, role")
        .eq("vendor_id", vendor_id)
        .eq("role", "employee")
        .order("last_name")
        .execute()
    )
    if response.data is None:
        raise RuntimeError("no user data.")
    return response.data

# render dataframe of all users underneath manager
def _render_managed_users(vendor_id: int | str) -> None:
    st.subheader("Users at your pharmacy")
    st.info(
        "View and edit current users assigned to you."
    )

    try:
        users = _get_managed_users(vendor_id)
    except Exception as error:
        st.error(f"Could not load users for your pharmacy: {error}")
        return

    if not users:
        st.caption("No employee accounts were found for your pharmacy.")
        return

    st.dataframe(
        [
            {
                "Name": " ".join(
                    filter(None, [user.get("first_name"), user.get("last_name")])
                ),
                "Username": user.get("username"),
                "Email": user.get("email"),
                "Phone": user.get("phone"),
            }
            for user in users
        ],
        hide_index=True,
        width="stretch",
    )

    user_labels = {}
    for user in users:
        name = " ".join(
            filter(None, [user.get("first_name"), user.get("last_name")])
        ) or "Name not provided"
        email = user.get("email") or "Email not provided"
        user_labels[user["user_id"]] = f"{name}  |  {email}"
    selected_user_id = st.selectbox(
        "Select a user",
        options=list(user_labels),
        format_func=lambda user_id: user_labels[user_id],
        key="settings_managed_user",
    )
    selected_user = next(user for user in users if user["user_id"] == selected_user_id)

    with st.container(border=True):
        st.markdown(f"**{user_labels[selected_user_id]}**")
        st.write(f"Username: {selected_user.get('username') or 'Not provided'}")
        st.write(f"Phone: {selected_user.get('phone') or 'Not provided'}")
        st.button(
            "Change this user's credentials",
            disabled=True,
            help=(
                "FEATURE PENDING"
            ),
            key=f"settings_change_credentials_{selected_user_id}",
        )


setup_page("Settings", icon=":material/settings:")
page_header("Settings")

# verify that a manager is currently logged-in, admin version of settings page PENDING
profile = st.session_state.get("user_info") or {}
is_manager = profile.get("role") == "manager"

# current account info display
st.subheader("Your account")
full_name = " ".join(
    filter(None, [profile.get("first_name"), profile.get("last_name")])
)
account_details = [
    ("Name", full_name or "Not provided"),
    ("Email", profile.get("email") or "Not provided"),
    ("Username", profile.get("username") or "Not provided"),
    ("Phone", profile.get("phone") or "Not provided"),
]
if profile.get("vendor_id") is not None:
    account_details.append(("Pharmacy ID", str(profile["vendor_id"])))

with st.container(border=True):
    detail_columns = st.columns(2)
    for index, (label, value) in enumerate(account_details):
        with detail_columns[index % 2]:
            st.markdown(f"**{label}**  \n{value}")

st.divider()

tab_titles = ["My credentials"]
if is_manager:
    tab_titles.extend(["Add user", "Manage users"])

tabs = st.tabs(tab_titles)
with tabs[0]:
    _render_password_settings()

# handle case for missing vendor_id for a manager, if this occurs, somehow.
if is_manager:
    with tabs[1]:
        _render_add_user()
    with tabs[2]:
        vendor_id = profile.get("vendor_id")
        if vendor_id is None:
            st.error("Your manager account is not assigned to a pharmacy.")
        else:
            _render_managed_users(vendor_id)


