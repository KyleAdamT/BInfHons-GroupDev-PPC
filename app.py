from pathlib import Path
import streamlit as st
from st_supabase_connection import SupabaseConnection
from db import _pharmacy_name, get_user_client
from ui import BLUE_02, THEMES, WHITE_01, apply_logo, apply_navigation_theme, current_theme, LOGO_BADGE

st.set_page_config(page_title="PPC Ltd.", page_icon=str(LOGO_BADGE), layout="wide")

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

def _on_theme_toggle() -> None:
    st.session_state.theme_mode = "dark" if st.session_state.theme_toggle else "light"

#hide streamlit default deploy button, it is irrelevant...
st.html(
    """
    <style>
    [data-testid="stAppDeployButton"] {
        display: none !important;
    }

    [data-testid="stStatusWidgetRunningIcon"] > * {
        display: none !important;
    }

    [data-testid="stStatusWidgetRunningIcon"]::after {
        content: "sync";
        display: inline-block;
        color: #6194C7;
        font-family: "Material Symbols Rounded";
        font-size: 1.25rem;
        font-feature-settings: "liga";
        font-variation-settings: "FILL" 0, "wght" 400, "GRAD" 0, "opsz" 24;
        line-height: 1;
        animation: ppc-sync-loading 1s linear infinite;
    }

    @keyframes ppc-sync-loading {
        to {
            transform: rotate(360deg);
        }
    }

    @media (prefers-reduced-motion: reduce) {
        [data-testid="stStatusWidgetRunningIcon"]::after {
            animation: none;
        }
    }
    </style>
    """
)

# check if user is logged in, display logo, store user info in current_user variable
if st.session_state.get("logged_in", False):
    apply_navigation_theme()
    apply_logo()
    current_user = st.session_state.get("user_info")

    #style the st.popover to be a circular button with a user icon in its centre
    if current_user is not None:
        account_theme = THEMES[current_theme()]
        account_text = BLUE_02 if current_theme() == "light" else account_theme["text"]
        account_heading = BLUE_02 if current_theme() == "light" else account_theme["heading_text"]
        account_icon = BLUE_02 if current_theme() == "light" else "#223148"
        account_surface = WHITE_01 if current_theme() == "light" else account_theme["card_bg"]
        account_border = "#cbd9e5" if current_theme() == "light" else account_theme["card_border"]
        st.markdown(
            f"""
            <style>
            .st-key-account_menu {{
                position: fixed;
                top: 22px;
                right: 50px;
                z-index: 1000000;
            }}

            .st-key-account_menu button {{
                display: flex;
                width: 42px;
                min-width: 42px;
                height: 42px;
                padding: 0 !important;
                border: 1px solid {account_border} !important;
                border-radius: 50% !important;
                background-color: {account_surface} !important;
                align-items: center;
                justify-content: center;
                position: relative;
                transition: transform 0.3s ease
            }}

            .st-key-account_menu button:hover {{
                transform: scale(1.1);
            }}

            .st-key-account_menu button [data-testid="stIconMaterial"]:first-of-type {{
                position: absolute;
                left: 50%;
                top: 50%;
                font-size: 34px !important;
                transform: translate(-50%, -50%);
            }}

            html body .st-key-account_menu button :is([data-testid="stIconMaterial"], svg, span) {{
                color: {account_icon} !important;
                fill: {account_icon} !important;
            }}

            .st-key-account_menu [data-testid="stPopoverButton"] > div > div[aria-hidden="true"] {{
                display: none !important;
            }}

            .st-key-account_menu button p {{
                width: 0;
                margin: 0;
                overflow: hidden;
                font-size: 0;
            }}

            [data-testid="stPopoverBody"] {{
                box-sizing: border-box;
                background-color: {account_surface} !important;
                border: 1px solid {account_border} !important;
                width: 17rem !important;
                min-width: 0 !important;
                max-width: calc(100vw - 2rem) !important;
                max-height: calc(100vh - 2rem) !important;
                padding: 0.75rem !important;
                overflow-y: auto;
            }}

            [data-testid="stPopoverBody"] p {{
                margin: 0 !important;
                line-height: 1.35;
            }}

            [data-testid="stPopoverBody"] h1,
            [data-testid="stPopoverBody"] h2,
            [data-testid="stPopoverBody"] h3 {{
                color: {account_heading} !important;
            }}

            html body [data-testid="stPopoverBody"] :is(p, label, span, div, button) {{
                color: {account_text} !important;
                -webkit-text-fill-color: {account_text} !important;
            }}

            html body [data-testid="stPopoverBody"] strong {{
                color: {account_heading} !important;
                -webkit-text-fill-color: {account_heading} !important;
            }}

            html body [data-testid="stPopoverBody"] :is(a, a *) {{
                color: {BLUE_02} !important;
                -webkit-text-fill-color: {BLUE_02} !important;
            }}

            html body [data-testid="stPopoverBody"] .st-key-btn_settings button,
            html body [data-testid="stPopoverBody"] .st-key-btn_logout button {{
                background-color: {account_surface} !important;
                border-color: {account_border} !important;
                color: {account_text} !important;
                -webkit-text-fill-color: {account_text} !important;
            }}

            .st-key-account_profile {{
                padding-bottom: 0.75rem;
            }}

            .st-key-account_footer [data-testid="stVerticalBlock"] {{
                gap: 0.4rem;
            }}

            .st-key-account_footer hr {{
                margin: 0.25rem 0;
            }}

            </style>
            """,
            unsafe_allow_html=True,
        )

         # dark mode: make the round profile button dark too
        if current_theme() == "dark":
            st.markdown(
                """
                <style>
                .st-key-account_menu button {
                    background-color: #e6edf3 !important;
                    border: 1px solid #2f3f55 !important;
                }
                .st-key-account_menu button [data-testid="stIconMaterial"],
                .st-key-account_menu button svg {
                    color: #223148 !important;
                    fill: #223148 !important;
                }
                </style>
                """,
                unsafe_allow_html=True,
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
            vendor_id = current_user.get("vendor_id")
            vendors = {}
            if vendor_id is not None:
                try:
                    vendor_response = (
                        get_user_client()
                        .table("vendors")
                        .select("id, name")
                        .execute()
                    )
                    if vendor_response.data is None:
                        raise RuntimeError("No Organisation data.")
                    vendors = {
                        vendor["id"]: vendor["name"]
                        for vendor in vendor_response.data
                    }
                except Exception as error:
                    st.error(f"Could not load Organisation names: {error}")
                        
            #display relevant account information drawing from supabase, with fallbacks for missing data
            st.subheader(full_name or "Account")
            profile_lines = []
            # only show the company when this user is assigned to a pharmacy
            if vendor_id is not None:
                profile_lines.append(f"**Organisation:** {_pharmacy_name(vendor_id, vendors)}")
            profile_lines += [
                f"**Email:** {current_user.get('email', 'Not provided')}",
                f"**Username:** {current_user.get('username', 'Not provided')}",
                f"**Phone Number:** {current_user.get('phone', 'Not provided')}",
            ]
            if current_user.get("role"):
                profile_lines.append(f"**Role:** {current_user['role']}")
                
            with st.container(key="account_profile"):
                st.markdown("  \n".join(profile_lines))
            st.toggle(
                "🌙 Dark mode",
                value=st.session_state.get("theme_mode", "light") == "dark",
                key="theme_toggle",
                on_change=_on_theme_toggle,
            )
            if st.button("Settings", width="stretch", key="btn_settings"):
                st.switch_page("pages/settings.py")
            with st.container(key="account_footer"):
                if st.button("Log out", width="stretch", key="btn_logout"):
                    do_logout()

    pages = [
        st.Page("home.py", title="Home", icon=":material/home:", default=True),
        st.Page("pages/student_spending.py", title="Student Spending", icon=":material/payments:"),
        st.Page("pages/promo.py", title="Promotions & Pricing ", icon=":material/sell:"),
        st.Page("pages/ops_hrs.py", title="Capacity Trends",  icon=":material/timeline:"),
        st.Page("pages/settings.py", title="Settings", visibility="hidden"),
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