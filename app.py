from pathlib import Path
import streamlit as st
from st_supabase_connection import SupabaseConnection

st.set_page_config(layout="wide")

#logs out the user, clears session state. app is rerun and shows log in screen once more
def do_logout():
    try:
        st.connection(
            "supabase_connection",
            type=SupabaseConnection,
        ).session_client().auth.sign_out()
    except Exception as e:
        st.error(f"Logout failed: {e}")
        return
    st.session_state.logged_in = False
    st.session_state.user_info = None
    st.rerun()

#hide streamlit default deploy button, it is irrelevant...
st.html(
    """
    <style>
    [data-testid="stAppDeployButton"] {
        display: none !important;
    }
    </style>
    """
)

# check if user is logged in, display logo, store user info in current_user variable
if st.session_state.get("logged_in", False):
    st.logo(str(Path(__file__).parent / "images" / "logo.png"), size="large")
    current_user = st.session_state.get("user_info")
    # check users current role, if superuser display a pharmacy selection dropdown in the sidebar
    if current_user and current_user.get("role") == "superuser":
        vendor_rows = (
            st.connection(
                "supabase_connection",
                type=SupabaseConnection,
            )
            .session_client()
            .table("vendors")
            .select("vendor_id, name")
            .order("name")
            .execute()
            .data
        )

        vendor_names = {row["vendor_id"]: row["name"] for row in vendor_rows}
        vendor_options = [None, *vendor_names.keys()]

        with st.sidebar:
            st.selectbox(
                "Pharmacy",
                options=vendor_options,
                format_func=lambda vendor_id: (
                    "All pharmacies"
                    if vendor_id is None
                    else vendor_names[vendor_id]
                ),
                key="selected_vendor_id",
            )

    #style the st.popover to be a circular button with a user icon in its centre
    if current_user is not None:
        st.html(
            """
            <style>
            .st-key-account_menu {
                position: fixed;
                top: 22px;
                right: 50px;
                z-index: 1000000;
            }

            .st-key-account_menu button {
                display: flex;
                width: 42px;
                min-width: 42px;
                height: 42px;
                padding: 0 !important;
                border: 1px solid #d3d3d3 !important;
                border-radius: 50% !important;
                background-color: #f0f2f6 !important;
                align-items: center;
                justify-content: center;
                position: relative;
                transition: transform 0.3s ease
            }

            .st-key-account_menu button:hover {
                transform: scale(1.1);
            }

            .st-key-account_menu button [data-testid="stIconMaterial"]:first-of-type {
                position: absolute;
                left: 50%;
                top: 50%;
                font-size: 34px !important;
                transform: translate(-50%, -50%);
            }

            .st-key-account_menu [data-testid="stPopoverButton"] > div > div[aria-hidden="true"] {
                display: none !important;
            }

            .st-key-account_menu button p {
                width: 0;
                margin: 0;
                overflow: hidden;
                font-size: 0;
            }

            [data-testid="stPopoverBody"] {
                box-sizing: border-box;
                width: 17rem !important;
                min-width: 0 !important;
                max-width: calc(100vw - 2rem) !important;
                max-height: calc(100vh - 2rem) !important;
                padding: 0.75rem !important;
                overflow-y: auto;
            }

            [data-testid="stPopoverBody"] p {
                margin: 0 !important;
                line-height: 1.35;
            }

            .st-key-account_profile {
                padding-bottom: 0.75rem;
            }

            .st-key-account_footer [data-testid="stVerticalBlock"] {
                gap: 0.4rem;
            }

            .st-key-account_footer hr {
                margin: 0.25rem 0;
            }

            </style>
            """
        )

        #popover menu for account information, only visible when user is logged in
        with st.popover(
            "Account",
            icon=":material/account_circle:",
            help="View your account information",
            key="account_menu",
        ):
            #grab user's name
            full_name = " ".join(
                filter(None, [current_user.get("first_name"), current_user.get("last_name")])
            )
            #display relevant account information drawing from supabase, with fallbacks for missing data
            st.subheader(full_name or "Account")
            profile_lines = [
                f"**Email:** {current_user.get('email', 'Not provided')}",
                f"**Username:** {current_user.get('username', 'Not provided')}",
                f"**Phone:** {current_user.get('phone', 'Not provided')}",
            ]
            if current_user.get("role"):
                profile_lines.append(f"**Role:** {current_user['role']}")
            with st.container(key="account_profile"):
                st.markdown("  \n".join(profile_lines))
            st.button("Settings", width="stretch", key="btn_settings")
            with st.container(key="account_footer"):
                st.button("My Profile", width="stretch", key="btn_profile")
                st.divider()
                if st.button("Log out", width="stretch", key="btn_logout"):
                    do_logout()

    pages = [
        st.Page("home.py", title="Home", icon=":material/home:", default=True),
        st.Page("pages/student_spending.py", title="Spending"),
        st.Page("pages/promo.py", title="Promotions"),
        st.Page("pages/ops_hrs.py", title="Demand"),
    ]
    position = "top"
#prepares login page -> home page redirect using st.page
#sidebar navigation is hidden when user is not logged in
else:
    pages = [
        st.Page("log_in.py", title="Log In", default=True),
        st.Page("home.py", title="Home"),
    ]
    position = "hidden"

st.navigation(pages, position=position).run()