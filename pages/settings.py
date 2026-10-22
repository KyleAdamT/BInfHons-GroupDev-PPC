"""Account settings and manager user-management scaffold."""

import string

import streamlit as st

from db import get_user_client
from ui import page_header, render_disclaimer, setup_page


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


def _render_add_user() -> None:
    st.subheader("Add a user")
    st.info(
        "PLACEHOLDER!!!!!"
    )

    with st.form("manager_add_user"):
        first_name, last_name = st.columns(2)
        with first_name:
            st.text_input("First name")
        with last_name:
            st.text_input("Last name")
        st.text_input("Username")
        st.text_input("Phone number")
        st.text_input("Email")
        submitted = st.form_submit_button("Create user", type="primary")

    if submitted:
        st.warning(
            "NO ACCOUNT CREATED WARNING HERE"
        )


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


def _render_managed_users(vendor_id: int | str) -> None:
    st.subheader("Users at your pharmacy")
    st.info(
        "PLACEHOLDER!!!!!"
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
                "Role": user.get("role"),
            }
            for user in users
        ],
        hide_index=True,
        width="stretch",
    )

    user_labels = {
        user["user_id"]: " ".join(
            filter(
                None,
                [
                    " ".join(
                        filter(None, [user.get("first_name"), user.get("last_name")])
                    ),
                    user.get("email"),
                ],
            )
        )
        for user in users
    }
    selected_user_id = st.selectbox(
        "select user",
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

profile = st.session_state.get("user_info") or {}
is_manager = profile.get("role") == "manager"

st.subheader("Your account")
full_name = " ".join(
    filter(None, [profile.get("first_name"), profile.get("last_name")])
)
account_details = [
    ("Name", full_name or "Not provided"),
    ("Email", profile.get("email") or "Not provided"),
    ("Username", profile.get("username") or "Not provided"),
    ("Phone", profile.get("phone") or "Not provided"),
    ("Role", profile.get("role") or "Not provided"),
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

if is_manager:
    with tabs[1]:
        _render_add_user()
    with tabs[2]:
        vendor_id = profile.get("vendor_id")
        if vendor_id is None:
            st.error("Your manager account is not assigned to a pharmacy.")
        else:
            _render_managed_users(vendor_id)

render_disclaimer()
