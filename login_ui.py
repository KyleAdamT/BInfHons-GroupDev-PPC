import base64

import streamlit as st

# Reuse the palette / paths from ui.py so the login page matches the rest of the app
from ui import BLUE_01, BLUE_02, NAVY_01, IMG_DIR, LOGO_BADGE, ALERT_TEXT, ORANGE_01, BLACK_01

SWISH_BG = IMG_DIR / "swish_background_inverted.svg"

PANEL_BG = "#E6F4FB"          # very light blue panel on the right 
PANEL_WIDTH = "40vw"
TAGLINE_COLOR = BLACK_01     # tagline 
DISCLAIMER_BG = ORANGE_01    # disclaimer box 
DISCLAIMER_TEXT_COLOR = ALERT_TEXT

TAGLINE = "Your pharmacy insights in one place"

LOGIN_DISCLAIMER_TITLE = "Insight Disclaimer!"
LOGIN_DISCLAIMER = (
    "Remember that by logging in you accept that the insights and suggestions "
    "provided by PPC Ltd. are based on inference and therefore cannot guarantee "
    "increased sales. All insights are based on BoschCard transactions only, and "
    "should not be used as an approximation of overall business operations."
)


@st.cache_data
def _b64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def apply_login_style() -> None:
    swish = _b64(str(SWISH_BG))
    st.markdown(
        f"""
        <style>
        /* no header / sidebar on the login page */
        [data-testid="stHeader"],
        [data-testid="stSidebar"],
        [data-testid="stSidebarCollapsedControl"],
        [data-testid="collapsedControl"] {{display: none;}}

        /* background with the blue swishes */
        [data-testid="stAppViewContainer"] {{
            background-color: #ffffff;
        }}

        /* swish background: only the area to the left of the panel */
        [data-testid="stAppViewContainer"]::before {{
            content: "";
            position: fixed; top: 0; left: 0; bottom: 0;
            right: {PANEL_WIDTH};
            background-image: url("data:image/svg+xml;base64,{swish}");
            background-repeat: no-repeat;
            background-position: left center;
            background-size: cover;
            z-index: 0;
        }}

        /* right-hand panel = the main block container */
        [data-testid="stMainBlockContainer"] {{
            position: fixed; top: 0; right: 0;
            width: {PANEL_WIDTH}; max-width: 100%; height: 100vh;
            padding: 2rem 2rem 12rem 2rem !important;   /* bottom space for the disclaimer */
            background: {PANEL_BG};
            overflow-y: auto;
        }}

        /* inputs: plain white bars */
        [data-testid="stTextInput"] [data-baseweb="input"],
        [data-testid="stTextInput"] [data-baseweb="base-input"],
        [data-testid="stTextInput"] input {{
            background: #ffffff !important;
            border: none !important;
        }}
        [data-testid="stTextInput"] button {{background: transparent !important;}}
        [data-testid="stTextInput"] [data-testid="InputInstructions"] {{display: none;}}

        /* tagline (fixed on the left) */
        .login-tagline {{
            position: fixed; top: 10vh; left: 4vw; max-width: 40vw;
            font-size: 3rem; font-weight: 700; line-height: 1.15;
            color: {BLUE_02}; z-index: 1;
        }}

        /* always-visible disclaimer, pinned to the bottom of the panel */
        .login-disclaimer {{
            position: fixed; bottom: 0; right: 0; width: {PANEL_WIDTH}; max-width: 100%;
            box-sizing: border-box; padding: 0.9rem 1.2rem;
            background: {DISCLAIMER_BG}; color: {DISCLAIMER_TEXT_COLOR};
            font-size: 0.7rem; line-height: 1.35; z-index: 9999;
        }}
        .login-disclaimer b {{display: block; margin-bottom: 0.2rem;}}

        /* small screens: drop the tagline so it doesn't sit under the panel */
        @media (max-width: 900px) {{ .login-tagline {{display: none;}} }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_tagline(text: str = TAGLINE) -> None:
    st.markdown(f'<div class="login-tagline">{text}</div>', unsafe_allow_html=True)


def render_logo(width: str = "11rem") -> None:
    """Centered circular logo at the top of the panel."""
    logo = _b64(str(LOGO_BADGE))
    st.markdown(
        f'<div style="text-align:center; margin-bottom:2rem;">'
        f'<img src="data:image/svg+xml;base64,{logo}" style="width:{width};"></div>',
        unsafe_allow_html=True,
    )


def render_login_disclaimer() -> None:
    """Disclaimer that is always showing (the other pages use the hover version in ui.py)."""
    st.markdown(
        f'<div class="login-disclaimer"><b>{LOGIN_DISCLAIMER_TITLE}</b>{LOGIN_DISCLAIMER}</div>',
        unsafe_allow_html=True,
    )