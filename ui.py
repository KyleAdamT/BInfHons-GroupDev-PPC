"""Shared UI pieces used by every page: page setup, logo, profile menu, disclaimer. Usage in a page: from ui import setup_page, page header, render_disclaimer"""

import streamlit as st

DISCLAIMER_TEXT = "Insight Disclaimer! Remember that the insights and suggestion provided by PPC Ltd. are based on inference and therefore cannot guarantee increased sales. All insights are based on BoschCard transactions only, and should not be used as an approximation of overall business operations."

def get_current_user_name() -> str:
    """Reads the profile that log_in.py saves in st.session_state.user_info"""
    info = st.session_state.get("user_info") or {}
    return info.get("first_name") or info.get("username") or "Guest"

def do_logout() -> None:
    """Clears the login flags that log_in.py uses, then returns to the login page. TODO (Kyle?): also call supabase sign_ou here if you want the server session ended."""
    st.session_state.logged_in = False
    st.session_state.user_info = None
    st.switch_page("log_in.py")


def apply_theme() -> None:
    """Shared look (header bar colors, nav size). Call once per page, or once in app.py.
    Header styling copied from home.py so every page matches."""
    st.markdown(
        """
        <style>
        [data-testid="stHeader"] {height: 5.5rem; background-color: #BFE3F5 !important;}
        [data-testid="stLogo"], [data-testid="stHeaderLogo"] {height: 4.5rem; max-width: none;}
        [data-testid="stMainBlockContainer"] {padding-top: 7rem;}
        [data-testid="stHeader"] a, [data-testid="stHeader"] button,
        [data-testid="stHeader"] span, [data-testid="stHeader"] p,
        [data-testid="stHeader"] svg {color: #1F2A44 !important; fill: #1F2A44;}
        [data-testid="stHeader"] a, [data-testid="stHeader"] a p,
        [data-testid="stHeader"] a span {font-size: 1.25rem !important; font-weight: 600 !important;}
        [data-testid="stHeader"] a:hover, [data-testid="stHeader"] button:hover {
            background-color: rgba(255, 255, 255, 0.5) !important;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def setup_page(title: str, icon: str = "📈") -> None:
    """Call first in every page. Sets the page layout (safe if already set)."""
    try: 
        st.set_page_config(
            page_title=title, page_icon=icon, layout="wide", initial_sidebar_state="expanded",
        )
    except st.errors.StreamlitAPIException:
        pass # app.py already called it (happens when app.py uses st.navigation)

    apply_theme()

    #Keep logged-out visitors off the page (like after a browser refresh)
    if not st.session_state.get("logged_in"):
        st.switch_page("log_in.py")


def page_header(title: str) -> None:
    """Page title on the left, profile dropdown on the top right."""
    title_col, profile_col =st.columns([6, 1])
    title_col.title(title)
    with profile_col:
        with st.popover(f"  {get_current_user_name()}", width="stretch"):
            # add in later st.page_link("pages/settings.py", label="Settings")
            st.button("Settings", width="stretch", key="btn_settings")
            st.button("My Profile", width="stretch", key="btn_profile")
            st.divider()
            if st.button("Log out", width="stretch", key="btn_logout"):
                do_logout()

def render_disclaimer(text: str = DISCLAIMER_TEXT) -> None:
    """Red '!' fixed at bottom right corner; shows text while hovering over"""
    st.markdown(
        f"""
        <style>
        .disclaimer {{postiton: fixed; bottom: 24px; right: 24px; z-index: 9999;}}
        .disclaimer .icon {{
            width: 42px; height 42px; border-radius: 50%;
             background: #d93025; color: #fff; font-weight: 800; font-size: 26px;
            display: flex; align-items: center; justify-content: center;
            cursor: help; box-shadow: 0 2px 8px rgba(0,0,0,.3);
        }}
        .disclaimer .text {{
            position: absolute; bottom: 52px; right: 0; width: 280px;
            background: #222; color: #fff; padding: 12px; border-radius: 8px;
            font-size: 13px; line-height: 1.4;
            opacity: 0; visibility: hidden; transition: opacity .2s;
        }}
        .disclaimer:hover .text {{opacity: 1; visibility: visible;}}
        </style>
        <div class="disclaimer">
            <div class="text">{text}</div>
            <div class="icon">!</div>
        </div>
        """,
        unsafe_allow_html=True
    )