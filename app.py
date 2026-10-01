from pathlib import Path
import streamlit as st

st.set_page_config(layout="wide")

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
            st.write(f"**Email:** {current_user.get('email', 'Not provided')}")
            st.write(f"**Username:** {current_user.get('username', 'Not provided')}")
            st.write(f"**Phone:** {current_user.get('phone', 'Not provided')}")
            if current_user.get("role"):
                st.write(f"**Role:** {current_user['role']}")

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