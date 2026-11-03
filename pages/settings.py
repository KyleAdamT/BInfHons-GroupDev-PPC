import re
import string

import streamlit as st

from db import _pharmacy_name, get_user_client, get_user_profile
from ui import apply_theme

apply_theme()

st.title("Settings")



# Helper function to check if the error is due to a duplicate username
def _is_duplicate_username_error(value: object) -> bool:
    error_text = str(value).lower()
    return (
        "username already exists" in error_text
        or (
            ("23505" in error_text or "duplicate key" in error_text)
            and "username" in error_text
        )
    )


def _show_duplicate_username_error() -> None:
    st.error("That username already exists. Please choose another username.")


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

# Save local session data data unchanged until the server-side update succeeds.
def _save_own_credential(
    profile: dict,
    field: str,
    value: str,
    current_password: str,
) -> bool:
    if not current_password:
        st.warning("Enter your current password to save this change.")
        return False

    try:
        response = get_user_client().functions.invoke(
            "user-edit-own-credentials",
            {
                "body": {
                    "field": field,
                    "value": value,
                    "current_password": current_password,
                },
                "responseType": "json",
            },
        )
    except Exception as error:
        status = getattr(error, "status", None)
        status_text = f" (HTTP {status})" if status is not None else ""
        if _is_duplicate_username_error(error):
            _show_duplicate_username_error()
        else:
            st.error(
                f"Could not update your credentials{status_text}. "
                "Please contact backend administrators."
            )
        return False

    message = response.get("message") if isinstance(response, dict) else None
    if message != "Credentials updated.":
        if _is_duplicate_username_error(response):
            _show_duplicate_username_error()
        else:
            st.error(
                "Your credentials could not be updated. "
                "Please contact backend administrators."
            )
        return False

    if field != "password":
        profile[field] = value
    return True

# normalise email locally to match the case-insensitive credential rules.
def _render_own_credential_field(
    profile: dict,
    field: str,
    label: str,
) -> None:
    with st.form(f"update_own_{field}"):
        if field == "password":
            value = st.text_input("New password", type="password")
            password_repeat = st.text_input(
                "Confirm new password", type="password"
            )
        else:
            value = st.text_input(label, value=profile.get(field) or "").strip()
            if field == "email":
                value = value.lower()
        current_password = st.text_input("Current password", type="password")
        submitted = st.form_submit_button(f"Save {label.lower()}", type="primary")

    if not submitted:
        return

    if field == "password":
        problems = _validate_password(value, password_repeat)
        if problems:
            for problem in problems:
                st.warning(problem)
            return
    elif field in {"first_name", "last_name", "username"} and not value:
        st.warning(f"{label} cannot be empty.")
        return
    elif field == "email" and not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", value
    ):
        st.warning("Enter a valid email address.")
        return
    elif field == "phone" and (not value.isdigit() or len(value) != 10):
        st.warning("Phone number must be exactly 10 digits.")
        return

    if field != "password":
        current_value = profile.get(field) or ""
        current_value = (
            current_value.strip().lower()
            if field == "email"
            else current_value.strip()
        )
        if value == current_value:
            st.info(f"Your {label.lower()} is already up to date.")
            return

    # stores a success message in the current session, reruns, then displays the message
    if _save_own_credential(profile, field, value, current_password):
        st.session_state["own_credential_success"] = (
            f"Your {label.lower()} has been updated."
        )
        st.session_state["own_credential_email_confirmation"] = field == "email"
        st.rerun(scope="app")


@st.dialog("Edit your credentials", width="medium")
def _render_own_credential_editor(profile: dict) -> None:
    st.caption("Update one item at a time. Your current password is required.")

    with st.expander("Profile", expanded=False):
        first_name_column, last_name_column = st.columns(2)
        with first_name_column:
            _render_own_credential_field(profile, "first_name", "First name")
        with last_name_column:
            _render_own_credential_field(profile, "last_name", "Last name")
        _render_own_credential_field(profile, "username", "Username")

    with st.expander("Contact information", expanded=False):
        st.caption("Your email address is also used to sign in.")
        email_column, phone_column = st.columns(2)
        with email_column:
            _render_own_credential_field(profile, "email", "Email address")
        with phone_column:
            _render_own_credential_field(profile, "phone", "Phone number")

    with st.expander("Security", expanded=False):
        _render_own_credential_field(profile, "password", "Password")

# managers may edit employees at their organisation, while superusers use the broader
# account-editing function with server-side auth checks.
def _render_credential_editor(user: dict, form_key: str) -> None:
    role = get_user_profile().get("role")
    is_superuser = role == "superuser"
    is_manager = role == "manager"
    if not is_superuser and not is_manager:
        st.error("You are not allowed to edit this account.")
        return

    st.markdown(f"**Edit credentials for {_person_name(user)}**")
    st.caption("Update the fields you need, then save your changes.")

    form_columns = st.columns([1, 2, 1])
    with form_columns[1]:
        with st.form(form_key):
            with st.expander("Profile", expanded=False):
                first_name_column, last_name_column = st.columns(2)
                with first_name_column:
                    first_name = st.text_input(
                        "First name", value=user.get("first_name") or ""
                    ).strip()
                with last_name_column:
                    last_name = st.text_input(
                        "Last name", value=user.get("last_name") or ""
                    ).strip()
                username = st.text_input(
                    "Username", value=user.get("username") or ""
                ).strip()

            with st.expander("Contact information", expanded=False):
                email_column, phone_column = st.columns(2)
                with email_column:
                    email = st.text_input(
                        "Email", value=user.get("email") or ""
                    ).strip().lower()
                with phone_column:
                    phone = st.text_input(
                        "Phone number", value=user.get("phone") or ""
                    ).strip()

            with st.expander("Security", expanded=False):
                new_password = st.text_input("New password", type="password")
                confirm_password = st.text_input(
                    "Confirm new password", type="password"
                )

            submitted = st.form_submit_button(
                "Save credentials", type="primary", width="stretch"
            )

    if not submitted:
        return

    # determine which fields have changed, and validate them. if any validation fails, display a warning and return early.
    first_name_changed = first_name != (user.get("first_name") or "").strip()
    last_name_changed = last_name != (user.get("last_name") or "").strip()
    username_changed = username != (user.get("username") or "").strip()
    email_changed = email != (user.get("email") or "").strip().lower()
    phone_changed = phone != (user.get("phone") or "").strip()
    password_changed = bool(new_password or confirm_password)

    if first_name_changed and not first_name:
        st.warning("First name cannot be empty.")
        return
    if last_name_changed and not last_name:
        st.warning("Last name cannot be empty.")
        return
    if username_changed and not username:
        st.warning("Username cannot be empty.")
        return
    if email_changed and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        st.warning("Enter a valid email address.")
        return
    if phone_changed and (not phone.isdigit() or len(phone) != 10):
        st.warning("Phone number must be exactly 10 digits.")
        return
    if password_changed:
        password_problems = _validate_password(new_password, confirm_password)
        if password_problems:
            for problem in password_problems:
                st.warning(problem)
            return

    # prepare a dictionary of the changed fields to send to the server. 
    # if no fields have changed, send nothing to supabase and 
    # display an info message and return early
    profile_updates = {}
    if first_name_changed:
        profile_updates["first_name"] = first_name
    if last_name_changed:
        profile_updates["last_name"] = last_name
    if username_changed:
        profile_updates["username"] = username
    if email_changed:
        profile_updates["email"] = email
    if phone_changed:
        profile_updates["phone"] = phone

    if not profile_updates and not password_changed:
        st.info("No credential changes to save.")
        return

    update_details = {"target_user_id": user["user_id"], **profile_updates}
    if password_changed:
        update_details["password"] = new_password
        # this function name is used to call the appropriate edge function on Supabase's end
    function_name = (
        "superuser-edit-manager-user" if is_superuser else "manager-edit-user"
    )
    try:
        response = get_user_client().functions.invoke(
            function_name,
            {"body": update_details, "responseType": "json"},
        )
    except Exception as error:
        status = getattr(error, "status", None)
        status_text = f" (HTTP {status})" if status is not None else ""
        if _is_duplicate_username_error(error):
            _show_duplicate_username_error()
        else:
            st.error(
                f"Could not update this account{status_text}. "
                "Please contact backend administrators."
            )
        return

    message = response.get("message") if isinstance(response, dict) else None
    if message != "Credentials updated.":
        if _is_duplicate_username_error(response):
            _show_duplicate_username_error()
        else:
            st.error(
                "The account credentials could not be updated. "
                "Please contact backend administrators."
            )
        return

    user.update(profile_updates)
    st.success("The account credentials were updated.")


# add an employee. this employee exists underneath the current logged-in manager in the hierarchy
# the form is reset after a successful submission, and a success message is displayed.
def _render_add_employee() -> None:
    st.subheader("Add an employee")
    st.caption("Create an employee account for your organisation. " \
               "Set a temporary initial password and share it with the employee through a secure channel. " 
               "They can change it after signing in.")

    if st.session_state.pop("manager_add_employee_reset", False):
        for field in (
            "first_name",
            "last_name",
            "username",
            "phone",
            "email",
            "initial_password",
            "password_repeat",
        ):
            st.session_state[f"manager_add_employee_{field}"] = ""
        st.success(st.session_state.pop("manager_add_employee_success"))

    form_columns = st.columns([1, 2, 1])
    with form_columns[1]:
        with st.form("manager_add_employee"):
            first_name, last_name = st.columns(2)
            with first_name:
                first_name_value = st.text_input(
                    "First name", key="manager_add_employee_first_name"
                )
            with last_name:
                last_name_value = st.text_input(
                    "Last name", key="manager_add_employee_last_name"
                )
            username_column, phone_column = st.columns(2)
            with username_column:
                username = st.text_input(
                    "Username", key="manager_add_employee_username"
                )
            with phone_column:
                phone = st.text_input(
                    "Phone number", key="manager_add_employee_phone"
                )
            email = st.text_input("Email", key="manager_add_employee_email")
            password_column, password_repeat_column = st.columns(2)
            with password_column:
                initial_password = st.text_input(
                    "Initial password",
                    type="password",
                    key="manager_add_employee_initial_password",
                )
            with password_repeat_column:
                password_repeat = st.text_input(
                    "Confirm initial password",
                    type="password",
                    key="manager_add_employee_password_repeat",
                )
            submit_column, validation_column = st.columns(
                [1, 5], vertical_alignment="bottom"
            )
            with submit_column:
                submitted = st.form_submit_button("Create employee", type="primary")
            with validation_column:
                validation_message = st.empty()

    if not submitted:
        return

    # normalises inputted user detail ahead of being sent to
    # supabase edge function for validation and creation
    # failure upon validation will display a warning and return early
    employee_details = {
        "first_name": first_name_value.strip(),
        "last_name": last_name_value.strip(),
        "username": username.strip(),
        "phone": phone.strip(),
        "email": email.strip().lower(),
    }
    required_fields = ("first_name", "last_name", "username", "email")
    if any(not employee_details[field] for field in required_fields):
        validation_message.markdown(
            "**:red[Please complete first name, last name, username, and email.]**"
        )
        return
    if "@" not in employee_details["email"]:
        validation_message.markdown("**:red[Enter a valid email address.]**")
        return

    password_problems = _validate_password(initial_password, password_repeat)
    if password_problems:
        validation_message.markdown(
            f"**:red[{' '.join(password_problems)}]**"
        )
        return

    employee_details["password"] = initial_password

    try:
        response = get_user_client().functions.invoke(
            "manager-create-user",
            {"body": employee_details, "responseType": "json"},
        )
    except Exception as error:
        status = getattr(error, "status", None)
        if _is_duplicate_username_error(error):
            _show_duplicate_username_error()
        elif status is not None:
            st.error(
                f"Could not create the employee (HTTP {status}). "
                "Please contact backend administrators."
            )
        else:
            st.error(
                "Could not create the employee. "
                "Please contact backend administrators."
            )
        return

    message = response.get("message") if isinstance(response, dict) else None
    if _is_duplicate_username_error(response):
        _show_duplicate_username_error()
        return
    if message == "User created.":
        st.session_state["manager_add_employee_success"] = "Employee added successfully."
        st.session_state["manager_add_employee_reset"] = True
        st.rerun()
    else:
        st.error(
            "The employee account could not be created. "
            "Please contact backend administrators."
        )

# retrieves employees assigned to the logged-in manager's organisation
# the edge function on supabase's end enforces this scope during edits, this query mirrors it
# so managers only see employees belonging to their organisation.
def _get_managed_employees(vendor_id: int | str) -> list[dict]:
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
        raise RuntimeError("No employee data was returned.")
    return response.data

# render dataframe of all employees underneath manager
def _render_managed_employees(vendor_id: int | str) -> None:
    st.subheader("Employees at your organisation")
    notice = st.session_state.pop("manager_employees_notice", None)
    if notice:
        st.success(notice)
    directory_version = st.session_state.get("manager_employees_directory_version", 0)

    try:
        employees = _get_managed_employees(vendor_id)
    except Exception as error:
        st.error(
            "Could not load employees for your organisation. "
            "Please contact backend administrators."
        )
        return

    if not employees:
        st.caption("No employee accounts were found for your organisation.")
        return

    table_rows = [
        {
            "Name": _person_name(employee),
            "Username": employee.get("username"),
            "Email": employee.get("email"),
            "Phone": employee.get("phone"),
        }
        for employee in employees
    ]
    selection = st.dataframe(
        table_rows,
        hide_index=True,
        width="stretch",
        on_select="rerun",
        selection_mode="single-row",
        key=f"manager_employees_table_{directory_version}",
    )

    selected_rows = selection.selection.rows
    if not selected_rows:
        st.caption("Select an employee row to edit their credentials.")
        return

    selected_row = selected_rows[0]
    if selected_row >= len(employees):
        st.error("The selected employee is no longer in the list. Refresh the page.")
        return

    selected_employee = employees[selected_row]
    with st.container(border=True):
        _render_credential_editor(
            selected_employee,
            f"manager_edit_credentials_{selected_employee['user_id']}",
        )
        _render_delete_account_button(
            selected_employee,
            f"manager_delete_employee_{selected_employee['user_id']}",
            manager_delete=True,
        )

# prepare superuser settings page, retrieving all data relevant to them
# superusers can view and edit all managers and users
def _get_admin_directory() -> tuple[list[dict], list[dict], dict]:
    profile = get_user_profile()
    if profile.get("role") != "superuser":
        raise PermissionError("Only superusers can view the account directory.")

    client = get_user_client()
    user_response = (
        client.table("users")
        .select(
            "user_id, first_name, last_name, username, email, phone, "
            "role, vendor_id, group_id"
        )
        .order("last_name")
        .execute()
    )
    if user_response.data is None:
        raise RuntimeError("No account directory data was returned.")

    vendor_response = (
        client.table("vendors")
        .select("id, name")
        .order("name")
        .execute()
    )
    if vendor_response.data is None:
        raise RuntimeError("No organisation directory data was returned.")

    
    users = user_response.data
    managers = [user for user in users if user.get("role") == "manager"]
    employees = [user for user in users if user.get("role") == "employee"]
    vendors = {vendor["id"]: vendor["name"] for vendor in vendor_response.data}
    return managers, employees, vendors


def _render_superuser_add_account() -> None:
    st.html(
        """
        <div style="margin-bottom: 1rem;">
            <h3 style="font-size: 1.75rem; font-weight: 600; line-height: 1.3; margin: 0 0 0.25rem;">
                Add a manager or employee
            </h3>
            <p style="font-size: 0.875rem; line-height: 1.5; margin: 0; opacity: 0.75;">
                Create an account and assign it to an organisation. A temporary password
                must be shared with the new account holder through a secure channel.
            </p>
        </div>
        """
    )
    try:
        vendor_response = (
            get_user_client()
            .table("vendors")
            .select("id, name")
            .order("name")
            .execute()
        )
    except Exception as error:
        st.error(
            "Could not load organisations. "
            "Please contact backend administrators."
        )
        return

    if vendor_response.data is None:
        st.error(
            "No organisation data was returned. "
            "Please contact backend administrators."
        )
        return
    if not vendor_response.data:
        st.warning("Add an organisation before creating a manager or employee.")
        return

    vendors = vendor_response.data
    vendor_labels = {
        vendor["id"]: vendor["name"] for vendor in vendors
    }

    # the form is reset after a successful submission, and a success message is displayed
    if st.session_state.pop("superuser_add_account_reset", False):
        for field in (
            "first_name",
            "last_name",
            "username",
            "phone",
            "email",
            "initial_password",
            "password_repeat",
        ):
            st.session_state[f"superuser_add_account_{field}"] = ""
        st.session_state["superuser_add_account_type"] = "Manager"
        st.success(st.session_state.pop("superuser_add_account_success"))

    form_columns = st.columns([1, 3, 1])
    with form_columns[1]:
        with st.container(key="superuser_add_account_form"):
            st.html(
                """
                <style>
                html body .st-key-superuser_add_account_form [data-testid="stForm"] [data-testid="stVerticalBlock"] {
                    gap: 0.5rem !important;
                }
                html body .st-key-superuser_add_account_form [data-testid="stWidgetLabel"] {
                    margin-bottom: 0;
                }
                </style>
                """
            )
            # account creation form, with fields for account type, organisation, name, username, phone, email, and password
            # the form is submitted to a supabase edge function for validation and creation
            with st.form("superuser_add_account"):
                account_type_column, vendor_column = st.columns([1, 2])
                with account_type_column:
                    account_type = st.radio(
                        "Account type",
                        ["Manager", "Employee"],
                        horizontal=True,
                        key="superuser_add_account_type",
                    )
                role = "manager" if account_type == "Manager" else "employee"
                with vendor_column:
                    vendor_id = st.selectbox(
                        "Organisation",
                        options=list(vendor_labels),
                        format_func=lambda selected_id: vendor_labels[selected_id],
                        filter_mode="contains",
                        key="superuser_add_account_vendor",
                    )
                first_name, last_name, username_column = st.columns(3)
                with first_name:
                    first_name_value = st.text_input(
                        "First name", key="superuser_add_account_first_name"
                    )
                with last_name:
                    last_name_value = st.text_input(
                        "Last name", key="superuser_add_account_last_name"
                    )
                with username_column:
                    username = st.text_input(
                        "Username", key="superuser_add_account_username"
                    )
                phone_column, email_column = st.columns(2)
                with phone_column:
                    phone = st.text_input(
                        "Phone number", key="superuser_add_account_phone"
                    )
                with email_column:
                    email = st.text_input(
                        "Email", key="superuser_add_account_email"
                    )
                password_column, password_repeat_column = st.columns(2)
                with password_column:
                    initial_password = st.text_input(
                        "Initial password",
                        type="password",
                        key="superuser_add_account_initial_password",
                    )
                with password_repeat_column:
                    password_repeat = st.text_input(
                        "Confirm initial password",
                        type="password",
                        key="superuser_add_account_password_repeat",
                    )
                submit_column, validation_column = st.columns(
                    [1, 5], vertical_alignment="bottom"
                )
                with submit_column:
                    submitted = st.form_submit_button(
                        "Create account", type="primary"
                    )
                with validation_column:
                    validation_message = st.empty()

    if not submitted:
        return

    account_details = {
        "role": role,
        "vendor_id": vendor_id,
        "first_name": first_name_value.strip(),
        "last_name": last_name_value.strip(),
        "username": username.strip(),
        "phone": phone.strip(),
        "email": email.strip().lower(),
    }
    if any(
        not account_details[field]
        for field in ("first_name", "last_name", "username", "phone", "email")
    ):
        validation_message.markdown("**:red[Complete all account fields.]**")
        return
    # regex for validating email addresses, ensuring they contain an '@' symbol and a domain
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", account_details["email"]):
        validation_message.markdown("**:red[Enter a valid email address.]**")
        return
    if not account_details["phone"].isdigit() or len(account_details["phone"]) != 10:
        validation_message.markdown(
            "**:red[Phone number must be exactly 10 digits.]**"
        )
        return

    password_problems = _validate_password(initial_password, password_repeat)
    if password_problems:
        validation_message.markdown(
            f"**:red[{' '.join(password_problems)}]**"
        )
        return

    account_details["password"] = initial_password
    try:
        client = get_user_client()
        session = client.auth.get_session()
        if session is None:
            st.error(
                "Your session has expired. Please log in again. "
                "If the problem continues, contact backend administrators."
            )
            return

        response = client.functions.invoke(
            "superuser-create-manager-plus-user",
            {
                "body": account_details,
                "headers": {
                    "Authorization": f"Bearer {session.access_token}",
                },
                "responseType": "json",
            },
        )
    except Exception as error:
        status = getattr(error, "status", None)
        status_text = f" (HTTP {status})" if status is not None else ""
        if _is_duplicate_username_error(error):
            _show_duplicate_username_error()
        else:
            st.error(
                f"Could not create the account{status_text}. "
                "Please contact backend administrators."
            )
        return

    message = response.get("message") if isinstance(response, dict) else None
    if _is_duplicate_username_error(response):
        _show_duplicate_username_error()
        return
    if message == "User created.":
        st.session_state["superuser_add_account_success"] = (
            f"{account_type} account created successfully."
        )
        st.session_state["superuser_add_account_reset"] = True
        st.rerun()
    else:
        st.error(
            "The account could not be created. "
            "Please contact backend administrators."
        )


# construct full name of a user record
def _person_name(user: dict) -> str:
    return " ".join(filter(None, [user.get("first_name"), user.get("last_name")])) or (
        "Name not provided"
    )

# manages deletion of an account, either by a superuser or a manager.
# the confirmation dialog is displayed first, and if confirmed, 
# the appropriate Supabase function is invoked to delete the account. 
# after deletion, the session state is updated to reflect the change.
# red button style applied for emphasis. red is a good warning colour, after all.
@st.dialog("Delete account")
def _confirm_delete_account(user: dict, manager_delete: bool = False) -> None:
    account_type = "manager" if user.get("role") == "manager" else "employee"
    st.warning(
        f"Delete {_person_name(user)}'s {account_type} account? "
        "This action cannot be undone."
    )
    cancel_column, delete_column = st.columns(2)
    with cancel_column:
        if st.button("Cancel", width="stretch", key=f"cancel_delete_{user['user_id']}"):
            st.rerun()
    with delete_column:
        confirm_key = f"confirm_delete_{user['user_id']}"
        st.html(
            f"""
            <style>
            .st-key-{confirm_key} button {{
                background-color: #d93025;
                border-color: #d93025;
                color: #ffffff;
            }}
            .st-key-{confirm_key} button:hover {{
                background-color: #b3261e;
                border-color: #b3261e;
                color: #ffffff;
            }}
            </style>
            """
        )
        confirmed = st.button(
            "Delete account",
            type="secondary",
            width="stretch",
            key=confirm_key,
        )

    if not confirmed:
        return

    function_name = (
        "manager-delete-user" if manager_delete else "superuser-delete-account"
    )
    try:
        response = get_user_client().functions.invoke(
            function_name,
            {
                "body": {"target_user_id": user["user_id"]},
                "responseType": "json",
            },
        )
    except Exception as error:
        status = getattr(error, "status", None)
        status_text = f" (HTTP {status})" if status is not None else ""
        st.error(
            f"Could not delete this account{status_text}. "
            "Please contact backend administrators."
        )
        return

    message = response.get("message") if isinstance(response, dict) else None
    if message != "Account deleted.":
        st.error(
            "The account could not be deleted. "
            "Please contact backend administrators."
        )
        return

    notice_key = (
        "manager_employees_notice" if manager_delete else "admin_directory_notice"
    )
    version_key = (
        "manager_employees_directory_version"
        if manager_delete
        else "admin_directory_version"
    )
    st.session_state[notice_key] = f"{_person_name(user)}'s account was deleted."
    st.session_state[version_key] = st.session_state.get(version_key, 0) + 1
    st.rerun()


def _render_delete_account_button(
    user: dict,
    key: str,
    manager_delete: bool = False,
) -> None:
    st.html(
        f"""
        <style>
        .st-key-{key} button {{
            background-color: #d93025;
            border-color: #d93025;
            color: #ffffff;
        }}
        .st-key-{key} button:hover {{
            background-color: #b3261e;
            border-color: #b3261e;
            color: #ffffff;
        }}
        </style>
        """
    )
    if st.button("Delete account", key=key, type="secondary"):
        _confirm_delete_account(user, manager_delete=manager_delete)


# display the selected section of the superuser account directory
def _render_admin_directory(
    section: str,
    managers: list[dict],
    employees: list[dict],
    vendors: dict,
) -> None:
    st.subheader(section)
    notice = st.session_state.pop("admin_directory_notice", None)
    if notice:
        st.success(notice)
    # the directory version is used to force a rerun of the dataframe when the underlying data changes
    # ensuring that the displayed data is always up to date.
    directory_version = st.session_state.get("admin_directory_version", 0)

    # prepare a mapping of vendor_id to list of managers for quick lookup
    managers_by_vendor: dict[int | str, list[dict]] = {}
    for manager in managers:
        vendor_id = manager.get("vendor_id")
        if vendor_id is not None:
            managers_by_vendor.setdefault(vendor_id, []).append(manager)

    # prepare manager per vendor ID, handle missing vendor_id and/or a lack of managers 
    def manager_labels_for(vendor_id: int | str | None) -> str:
        if vendor_id is None:
            return "Not assigned to an organisation"
        matching = managers_by_vendor.get(vendor_id, [])
        if not matching:
            return "No manager at this organisation"
        return ", ".join(_person_name(manager) for manager in matching)

    if section == "Manage Managers":
        if not managers:
            st.caption("No Manager accounts were found.")
        else:
            manager_table_rows = [
                {
                    "Name": _person_name(manager),
                    "Email": manager.get("email"),
                    "Username": manager.get("username"),
                    "Phone": manager.get("phone"),
                    "Organisation": _pharmacy_name(manager.get("vendor_id"), vendors),
                    "Employees at organisation": sum(
                        employee.get("vendor_id") == manager.get("vendor_id")
                        for employee in employees
                    ) if manager.get("vendor_id") is not None else 0,
                }
                for manager in managers
            ]
            manager_selection = st.dataframe(
                manager_table_rows,
                hide_index=True,
                width="stretch",
                on_select="rerun",
                selection_mode="single-row",
                key=f"admin_managers_table_{directory_version}",
            )

            selected_manager_rows = manager_selection.selection.rows
            if selected_manager_rows:
                selected_manager_row = selected_manager_rows[0]
                if selected_manager_row >= len(managers):
                    st.error("The selected manager is no longer in the list. Refresh the page.")
                    return

                selected_manager = managers[selected_manager_row]
                _render_credential_editor(
                    selected_manager,
                    f"admin_edit_manager_credentials_{selected_manager['user_id']}",
                )
                _render_delete_account_button(
                    selected_manager,
                    f"admin_delete_manager_{selected_manager['user_id']}",
                )
                manager_employees = [
                    employee
                    for employee in employees
                    if selected_manager.get("vendor_id") is not None
                    and employee.get("vendor_id") == selected_manager.get("vendor_id")
                ]
                if manager_employees:
                    manager_employee_rows = [
                        {
                            "Name": _person_name(employee),
                            "Username": employee.get("username"),
                            "Email": employee.get("email"),
                            "Phone": employee.get("phone"),
                        }
                        for employee in manager_employees
                    ]
                    employee_selection = st.dataframe(
                        manager_employee_rows,
                        hide_index=True,
                        width="stretch",
                        on_select="rerun",
                        selection_mode="single-row",
                        key=(
                            f"admin_manager_employees_{selected_manager['user_id']}"
                            f"_{directory_version}"
                        ),
                    )
                    selected_employee_rows = employee_selection.selection.rows
                    if selected_employee_rows:
                        selected_employee_row = selected_employee_rows[0]
                        if selected_employee_row >= len(manager_employees):
                            st.error("The selected Employee is no longer in the list. Refresh the page.")
                            return
                        selected_employee = manager_employees[selected_employee_row]
                        _render_credential_editor(
                            selected_employee,
                            f"admin_manager_employee_credentials_{selected_employee['user_id']}",
                        )
                        _render_delete_account_button(
                            selected_employee,
                            f"admin_delete_manager_employee_{selected_employee['user_id']}",
                        )
                    else:
                        st.caption("Select an employee row to edit their credentials.")
                else:
                    st.caption("No employees were found at this manager's organisation.")
            else:
                st.caption("Select a manager row to edit their credentials and view employees at their organisation.")

    else:
        if not employees:
            st.caption("No employee accounts were found.")
        else:
            organisation_options = sorted(
                {
                    employee.get("vendor_id")
                    for employee in employees
                    if employee.get("vendor_id") is not None
                },
                key=lambda vendor_id: str(vendor_id),
            )
            selected_vendor_id = st.selectbox(
                "Filter employees by organisation",
                options=[None, *organisation_options],
                format_func=lambda vendor_id: (
                    "All organisations"
                    if vendor_id is None
                    else vendors.get(vendor_id, f"Organisation {vendor_id}")
                ),
                key="settings_admin_selected_organisation",
            )
            # filter the list of employees to those in the selected organisation,
            # or show all employees when no organisation is selected
            visible_employees = [
                employee
                for employee in employees
                if selected_vendor_id is None
                or employee.get("vendor_id") == selected_vendor_id
            ]
            # show employees across all organisations, with an organisation filter
            # offers a per-row checkbox to select a single user to edit
            employee_table_rows = [
                {
                    "Name": _person_name(employee),
                    "Username": employee.get("username"),
                    "Email": employee.get("email"),
                    "Phone": employee.get("phone"),
                    "Organisation": _pharmacy_name(
                        employee.get("vendor_id"), vendors
                    ),
                    "Manager(s) at organisation": manager_labels_for(
                        employee.get("vendor_id")
                    ),
                }
                for employee in visible_employees
            ]
            employee_selection = st.dataframe(
                employee_table_rows,
                hide_index=True,
                width="stretch",
                on_select="rerun",
                selection_mode="single-row",
                key=f"admin_users_table_{directory_version}",
            )
            selected_employee_rows = employee_selection.selection.rows
            if selected_employee_rows:
                selected_employee_row = selected_employee_rows[0]
                if selected_employee_row >= len(visible_employees):
                    st.error("The selected Employee is no longer in the list. Refresh the page.")
                    return
                selected_employee = visible_employees[selected_employee_row]
                _render_credential_editor(
                    selected_employee,
                    f"admin_edit_employee_credentials_{selected_employee['user_id']}",
                )
                _render_delete_account_button(
                    selected_employee,
                    f"admin_delete_employee_{selected_employee['user_id']}",
                )
            else:
                st.caption("Select an employee row to edit their credentials.")

profile = get_user_profile()
credential_notice = st.session_state.pop("own_credential_success", None)
if credential_notice:
    st.success(credential_notice)
    if st.session_state.pop("own_credential_email_confirmation", False):
        st.info(
            "If email confirmation is enabled, verify the new "
            "address before using it to sign in."
        )

# The UI exposes management tabs according to the user's currently validated role
# edge functions still enforce authorization independently.
is_manager = profile.get("role") == "manager"
is_superuser = profile.get("role") == "superuser"

admin_directory = None
admin_directory_error = None
if is_superuser:
    try:
        admin_directory = _get_admin_directory()
    except Exception as error:
        admin_directory_error = error

tab_titles = ["My Information"]
if is_manager:
    tab_titles.extend(["Add Employee", "Manage Employees"])
elif is_superuser:
    tab_titles.extend(["Add Account", "Manage Managers", "Manage Employees"])

tabs = st.tabs(tab_titles)
for tab_title, tab in zip(tab_titles, tabs):
    with tab:
        if tab_title == "My Information":
            st.subheader("Your account")
            full_name = " ".join(
                filter(None, [profile.get("first_name"), profile.get("last_name")])
            )

            vendor_id = profile.get("vendor_id")

            account_details = [
                ("Name", full_name or "Not provided"),
                ("Email", profile.get("email") or "Not provided"),
                ("Username", profile.get("username") or "Not provided"),
                ("Phone Number", profile.get("phone") or "Not provided"),
            ]
            # only look up and show the organisation when this account is assigned to one
            if vendor_id is not None:
                vendor_rows = (
                    get_user_client()
                    .table("vendors")
                    .select("id, name")
                    .eq("id", vendor_id)
                    .execute()
                    .data
                ) or []
                vendors = {row["id"]: row["name"] for row in vendor_rows}

                account_details.append(
                    ("Organisation", _pharmacy_name(vendor_id, vendors))
                )

            group_id = profile.get("group_id")
            if is_manager and group_id is not None:
                try:
                    group_rows = (
                        get_user_client()
                        .table("vendor_group")
                        .select("id, group")
                        .eq("id", group_id)
                        .limit(1)
                        .execute()
                        .data
                    )
                except Exception as error:
                    st.error(
                        "Could not load your organisation group. "
                        "Please contact backend administrators."
                    )
                else:
                    if not group_rows:
                        st.error(
                            "Your account is linked to an organisation group "
                            "that could not be found. Please contact backend "
                            "administrators."
                        )
                    else:
                        account_details.append(("Franchise", group_rows[0]["group"]))

            with st.container(border=True, key="settings-account-card"):
                detail_columns = st.columns(2)
                for index, (label, value) in enumerate(account_details):
                    with detail_columns[index % 2]:
                        st.markdown(f"**{label}**  \n{value}")
                if st.button(
                    "Edit credentials",
                    type="primary",
                    key="edit_own_credentials",
                ):
                    _render_own_credential_editor(profile)
        elif tab_title == "Add Employee":
            _render_add_employee()
        elif tab_title == "Manage Employees" and is_manager:
            vendor_id = profile.get("vendor_id")
            if vendor_id is None:
                st.error("Your manager account is not assigned to an organisation.")
            else:
                _render_managed_employees(vendor_id)
        elif tab_title == "Add Account":
            _render_superuser_add_account()
        elif tab_title in {"Manage Managers", "Manage Employees"} and is_superuser:
            if admin_directory_error is not None:
                st.error(
                    "Could not load the manager and employee directory. "
                    "Please contact backend administrators."
                )
            elif admin_directory is not None:
                _render_admin_directory(tab_title, *admin_directory)
