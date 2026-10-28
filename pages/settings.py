import re
import string

import streamlit as st

from db import get_user_client, get_user_profile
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


def _render_account_details(profile: dict) -> None:
    st.subheader("Update your account details")
    st.caption("Your email address is also used to sign in.")

    with st.form("update_account_details"):
        email = st.text_input("Email", value=profile.get("email") or "").strip().lower()
        phone = st.text_input("Phone number", value=profile.get("phone") or "").strip()
        submitted = st.form_submit_button("Save details", type="primary")

    if not submitted:
        return

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        st.warning("Enter a valid email address.")
        return
    if not phone.isdigit() or len(phone) != 10:
        st.warning("Phone number must be exactly 10 digits.")
        return

    email_changed = email != (profile.get("email") or "").strip().lower()
    phone_changed = phone != (profile.get("phone") or "").strip()
    if not email_changed and not phone_changed:
        st.info("Your account details are already up to date.")
        return

    auth_updates = {}
    if email_changed:
        auth_updates["email"] = email
    if phone_changed:
        auth_updates["data"] = {"phone": phone}

    try:
        get_user_client().auth.update_user(auth_updates)
    except Exception as error:
        st.error(f"Could not update your authentication details: {error}")
        return

    profile_updates = {}
    if email_changed:
        profile_updates["email"] = email
    if phone_changed:
        profile_updates["phone"] = phone

    try:
        (
            get_user_client()
            .table("users")
            .update(profile_updates)
            .eq("user_id", profile["user_id"])
            .execute()
        )
    except Exception as error:
        st.error(
            "Your authentication details were updated, but saving your profile "
            f"details failed: {error}"
        )
        return

    profile.update(profile_updates)
    if email_changed:
        st.success(
            "Your email address has been updated. If email confirmation is "
            "enabled, verify the new address before using it to sign in."
        )
    else:
        st.success("Your phone number has been updated.")


def _render_credential_editor(user: dict, form_key: str) -> None:
    st.markdown(f"**Edit credentials for {_person_name(user)}**")
    st.caption(
        "Email and phone updates are attempted on the profile. Changing another "
        "account's Supabase Auth email or password requires a privileged "
        "Supabase function."
    )

    with st.form(form_key):
        email = st.text_input("Email", value=user.get("email") or "").strip().lower()
        phone = st.text_input(
            "Phone number", value=user.get("phone") or ""
        ).strip()
        new_password = st.text_input(
            "New password (not currently supported)", type="password"
        )
        confirm_password = st.text_input(
            "Confirm new password", type="password"
        )
        submitted = st.form_submit_button("Save credentials", type="primary")

    if not submitted:
        return

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        st.warning("Enter a valid email address.")
        return
    if not phone.isdigit() or len(phone) != 10:
        st.warning("Phone number must be exactly 10 digits.")
        return
    if (new_password or confirm_password) and new_password != confirm_password:
        st.warning("Passwords must match.")
        return
    if new_password:
        password_problems = _validate_password(new_password, confirm_password)
        if password_problems:
            for problem in password_problems:
                st.warning(problem)
            return

    profile_updates = {}
    if email != (user.get("email") or "").strip().lower():
        profile_updates["email"] = email
    if phone != (user.get("phone") or "").strip():
        profile_updates["phone"] = phone

    if profile_updates:
        try:
            result = (
                get_user_client()
                .table("users")
                .update(profile_updates)
                .eq("user_id", user["user_id"])
                .select("user_id")
                .execute()
            )
        except Exception as error:
            st.error(
                "Could not update this profile through Supabase. Check the "
                f"connection and users-table permissions. Details: {error}"
            )
            # TODO: move profile and Auth credential changes to a privileged
            # Supabase function with explicit role and pharmacy authorization.
            return

        if not result.data:
            st.error(
                "Supabase did not return an updated profile. Check the "
                "connection and users-table permissions."
            )
        else:
            user.update(profile_updates)
            st.success("The profile email and phone updates were saved.")

    if "email" in profile_updates:
        st.warning(
            "The profile email was changed, but the account's Supabase Auth "
            "login email was not. Auth email updates require the privileged "
            "Supabase function (TODO)."
        )
    if new_password:
        st.warning(
            "The password was not changed. Updating another account's Supabase "
            "Auth password requires the privileged Supabase function (TODO)."
        )
    if not profile_updates and not new_password:
        st.info("No credential changes to save.")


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
    # select from a list of users under a certain pharmacy    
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
        _render_credential_editor(
            selected_user,
            f"manager_edit_credentials_{selected_user_id}",
        )

# prepare admin settings page, retrieving all data relevant to them
def _get_admin_directory() -> tuple[list[dict], list[dict], dict]:
    profile = get_user_profile()
    if profile.get("role") != "superuser":
        raise PermissionError("Only superusers can view the user directory.")

    client = get_user_client()
    user_response = (
        client.table("users")
        .select(
            "user_id, first_name, last_name, username, email, phone, role, vendor_id"
        )
        .order("last_name")
        .execute()
    )
    if user_response.data is None:
        raise RuntimeError("Supabase returned no data for the user directory.")

    vendor_response = (
        client.table("vendors")
        .select("vendor_id, name")
        .order("name")
        .execute()
    )
    if vendor_response.data is None:
        raise RuntimeError("Supabase returned no data for the pharmacy directory.")

    
    users = user_response.data
    managers = [user for user in users if user.get("role") == "manager"]
    employees = [user for user in users if user.get("role") == "employee"]
    vendors = {vendor["vendor_id"]: vendor["name"] for vendor in vendor_response.data}
    return managers, employees, vendors

# construct full name of a user record
def _person_name(user: dict) -> str:
    return " ".join(filter(None, [user.get("first_name"), user.get("last_name")])) or (
        "Name not provided"
    )

# handles pharamcy name + its respective ID, handles case where vendor_id is empty as well
def _pharmacy_name(vendor_id: int | str | None, vendors: dict) -> str:
    if vendor_id is None:
        return "Not assigned"
    return vendors.get(vendor_id, f"Pharmacy {vendor_id}")

# display unique admin/superuser version of settings page, more robust than manager variant of the page
def _render_admin_directory() -> None:
    st.subheader("Managers and users")
    st.info(
        "Users and managers are associated here by pharmacy (vendor_id). "
        "If a pharmacy has multiple managers, all of them are shown for its users; "
        "the current data model does not identify a single manager per user."
    )

    try:
        managers, employees, vendors = _get_admin_directory()
    except Exception as error:
        st.error(f"Could not load the manager and user directory: {error}")
        return

    managers_by_vendor: dict[int | str, list[dict]] = {}
    for manager in managers:
        vendor_id = manager.get("vendor_id")
        if vendor_id is not None:
            managers_by_vendor.setdefault(vendor_id, []).append(manager)

    # prepare manager per vendor ID, handle missing vendor_id and lack of managers 
    def manager_labels_for(vendor_id: int | str | None) -> str:
        if vendor_id is None:
            return "Not assigned to a pharmacy"
        matching = managers_by_vendor.get(vendor_id, [])
        if not matching:
            return "No manager at this pharmacy"
        return ", ".join(_person_name(manager) for manager in matching)

    manager_tab, user_tab = st.tabs(["Managers", "Users"])
    # display managers table
    with manager_tab:
        if not managers:
            st.caption("No manager accounts were found.")
        else:
            st.dataframe(
                [
                    {
                        "Name": _person_name(manager),
                        "Email": manager.get("email"),
                        "Username": manager.get("username"),
                        "Phone": manager.get("phone"),
                        "Pharmacy": _pharmacy_name(manager.get("vendor_id"), vendors),
                        "Employees at pharmacy": sum(
                            employee.get("vendor_id") == manager.get("vendor_id")
                            for employee in employees
                        ) if manager.get("vendor_id") is not None else 0,
                    }
                    for manager in managers
                ],
                hide_index=True,
                width="stretch",
            )

            manager_options = {
                manager["user_id"]: f"{_person_name(manager)} | "
                f"{_pharmacy_name(manager.get('vendor_id'), vendors)}"
                for manager in managers
            }
            # select from a list of users (based on pharamcy + manager)
            selected_manager_id = st.selectbox(
                "View users at a manager's pharmacy",
                options=list(manager_options),
                format_func=lambda user_id: manager_options[user_id],
                key="settings_admin_selected_manager",
            )
            selected_manager = next(
                manager for manager in managers
                if manager["user_id"] == selected_manager_id
            )
            _render_credential_editor(
                selected_manager,
                f"admin_edit_manager_credentials_{selected_manager_id}",
            )
            manager_employees = [
                employee
                for employee in employees
                if selected_manager.get("vendor_id") is not None
                and employee.get("vendor_id") == selected_manager.get("vendor_id")
            ]
            # display table of users under manager
            if manager_employees:
                st.dataframe(
                    [
                        {
                            "Name": _person_name(employee),
                            "Username": employee.get("username"),
                            "Email": employee.get("email"),
                            "Phone": employee.get("phone"),
                        }
                        for employee in manager_employees
                    ],
                    hide_index=True,
                    width="stretch",
                )
            else:
                st.caption("No users were found at this manager's pharmacy.")

    with user_tab:
        if not employees:
            st.caption("No user accounts were found.")
        else:
            pharmacy_options = sorted(
                {
                    employee.get("vendor_id")
                    for employee in employees
                    if employee.get("vendor_id") is not None
                },
                key=lambda vendor_id: str(vendor_id),
            )
            selected_vendor_id = st.selectbox(
                "Filter users by pharmacy",
                options=[None, *pharmacy_options],
                format_func=lambda vendor_id: (
                    "All pharmacies"
                    if vendor_id is None
                    else vendors.get(vendor_id, f"Pharmacy {vendor_id}")
                ),
                key="settings_admin_selected_pharmacy",
            )
            visible_employees = [
                employee
                for employee in employees
                if selected_vendor_id is None
                or employee.get("vendor_id") == selected_vendor_id
            ]
            # show entire list of users, unbound by pharmacy (option to filter by pharmacy)
            st.dataframe(
                [
                    {
                        "Name": _person_name(employee),
                        "Username": employee.get("username"),
                        "Email": employee.get("email"),
                        "Phone": employee.get("phone"),
                        "Pharmacy": _pharmacy_name(
                            employee.get("vendor_id"), vendors
                        ),
                        "Manager(s) at pharmacy": manager_labels_for(
                            employee.get("vendor_id")
                        ),
                    }
                    for employee in visible_employees
                ],
                hide_index=True,
                width="stretch",
            )
            employee_options = {
                employee["user_id"]: (
                    f"{_person_name(employee)} | "
                    f"{_pharmacy_name(employee.get('vendor_id'), vendors)}"
                )
                for employee in visible_employees
            }
            selected_employee_id = st.selectbox(
                "Select a user to edit credentials",
                options=list(employee_options),
                format_func=lambda user_id: employee_options[user_id],
                key="settings_admin_selected_employee",
            )
            selected_employee = next(
                employee
                for employee in visible_employees
                if employee["user_id"] == selected_employee_id
            )
            _render_credential_editor(
                selected_employee,
                f"admin_edit_employee_credentials_{selected_employee_id}",
            )


setup_page("Settings", icon=":material/settings:")
page_header("Settings")

profile = get_user_profile()
is_manager = profile.get("role") == "manager"
is_superuser = profile.get("role") == "superuser"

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

tab_titles = ["My credentials", "Account details"]
if is_manager:
    tab_titles.extend(["Add user", "Manage users"])
if is_superuser:
    tab_titles.append("Manage accounts")

tabs = st.tabs(tab_titles)
with tabs[0]:
    _render_password_settings()
with tabs[1]:
    _render_account_details(profile)

# handle case for missing vendor_id for a manager, if this occurs, somehow.
if is_manager:
    with tabs[2]:
        _render_add_user()
    with tabs[3]:
        vendor_id = profile.get("vendor_id")
        if vendor_id is None:
            st.error("Your manager account is not assigned to a pharmacy.")
        else:
            _render_managed_users(vendor_id)

if is_superuser:
    with tabs[-1]:
        _render_admin_directory()
