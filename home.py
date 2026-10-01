import base64
from pathlib import Path
import streamlit as st

st.set_page_config(layout="wide") 

#logo
IMG_DIR = Path(__file__).parent / "images"
LOGO_PATH = IMG_DIR / "logo.png"  

st.logo(str(LOGO_PATH), size="large")

st.markdown(
    """
    <style>
    /* Taller header */
    [data-testid="stHeader"] {
        height: 5.5rem;
    }

    /* The logo itself */
    [data-testid="stLogo"],
    [data-testid="stHeaderLogo"] {
        height: 4.5rem;
        max-width: none;
    }

    /* Push page content down */
    [data-testid="stMainBlockContainer"] {
        padding-top: 7rem;
    }
        
    /* Baby blue header */
    [data-testid="stHeader"] {
        background-color: #BFE3F5 !important;
    }

    /* Dark text/icons so they stay readable on the light background */
    [data-testid="stHeader"] a,
    [data-testid="stHeader"] button,
    [data-testid="stHeader"] span,
    [data-testid="stHeader"] p,
    [data-testid="stHeader"] svg {
        color: #1F2A44 !important;
        fill: #1F2A44;
    }

        /* Nav tab size */
    [data-testid="stHeader"] a,
    [data-testid="stHeader"] a p,
    [data-testid="stHeader"] a span {
        font-size: 1.25rem !important;
        font-weight: 600 !important;
    }

    /* subtle highlight for the active/hovered nav link */
    [data-testid="stHeader"] a:hover,
    [data-testid="stHeader"] button:hover {
        background-color: rgba(255, 255, 255, 0.5) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

#Image types
MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}

@st.cache_data
def img_to_data_uri(stem: str) -> str:
    # Match by filename without extension, case-insensitive
    matches = [
        p for p in IMG_DIR.iterdir()
        if p.stem.lower() == stem.lower() and p.suffix.lower() in MIME_TYPES
    ]
    if not matches:
        raise FileNotFoundError(f"No image named '{stem}' in {IMG_DIR}")
    path = matches[0]
    encoded = base64.b64encode(path.read_bytes()).decode()
    return f"data:{MIME_TYPES[path.suffix.lower()]};base64,{encoded}"

#Cards
def card_css(key: str, image_file: str) -> str:
    uri = img_to_data_uri(image_file)
    return f"""
    .st-key-{key} button {{
        height: 240px;
        border: none;
        border-radius: 8px;
        background-image: linear-gradient(rgba(0,0,0,0.45), rgba(0,0,0,0.45)), url("{uri}");
        background-size: cover;
        background-position: center;
    }}
    .st-key-{key} button:hover {{
        background-image: linear-gradient(rgba(0,0,0,0.25), rgba(0,0,0,0.25)), url("{uri}");
    }}
    .st-key-{key} button p {{
        font-size: 2.2rem;
        font-weight: 800;
        color: white;
        text-shadow: 0 2px 6px rgba(0,0,0,0.8);
        white-space: normal;
        overflow: visible;
        text-overflow: clip;
        line-height: 1.15;
    }}
    """

def home():
    st.title("Welcome to PPC Ltd.")

    cards = {
        "f1": "student_spending",
        "f2": "promo",
        "f3": "calander", 
    }

    css = "".join(card_css(key, file) for key, file in cards.items())
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    about_col, grid_col = st.columns([1, 3], gap="large")

    with about_col:
        with st.container(border=True, height=360):
            st.subheader("About Us")
            st.write("PPC Ltd. ...your company description here...")

    with grid_col:
        row1 = st.columns(2)
        row2 = st.columns(2)

        if row1[0].button("Student Spending", key="f1", use_container_width=True):
            st.switch_page("pages/student_spending.py")
        if row1[1].button("Promotion Analysis", key="f2", use_container_width=True):
            st.switch_page("pages/promo.py")
        if row2[0].button("Seasonal Demand", key="f3", use_container_width=True):
            st.switch_page("pages/ops_hrs.py")
        #if row2[1].button("Settings", key="settings", use_container_width=True):
            #st.switch_page("pages/settings.py")

# Navigation
pages = [
    st.Page(home, title="Home", icon=":material/home:", default=True),
    st.Page("pages/student_spending.py", title="Spending"),
    st.Page("pages/promo.py", title="Promotions"),
    st.Page("pages/ops_hrs.py", title="Demand"),
    #st.Page("pages/settings.py", title="Settings"),
]

nav = st.navigation(pages, position="top")  # top bar 
nav.run()