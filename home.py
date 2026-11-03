import base64
from pathlib import Path
import streamlit as st

from ui import apply_theme, current_theme

current_user = st.session_state.get("user_info")
if not st.session_state.get("logged_in") or current_user is None:
    st.switch_page("log_in.py")

IMG_DIR = Path(__file__).parent / "images"

apply_theme()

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
    #displays a success message if the user has just signed up. only displays once.
    signup_success_message = st.session_state.pop("signup_success_message", None)
    if signup_success_message:
        st.success(signup_success_message)

    cards = {
        "f1": "student_spending",
        "f2": "promo",
        "f3": "calander", 
        "f4": "settings",
    }

    home_text = "#4A7BB0" if current_theme() == "light" else "#e6edf3"
    css = "".join(card_css(key, file) for key, file in cards.items())
    css += """
    [data-testid="stMainBlockContainer"] {
        color: {home_text} !important;
    }
    [data-testid="stMainBlockContainer"] :is(h1, h2, h3, h4, h5, h6, p, li, strong) {
        color: {home_text} !important;
        -webkit-text-fill-color: {home_text} !important;
    }
    .st-key-about_box, .st-key-helps_box {
                border: 2px solid var(--chart-card-border) !important;
                border-radius: 8px;
    }
    [data-testid="stMainBlockContainer"] .st-key-f1 button p,
    [data-testid="stMainBlockContainer"] .st-key-f2 button p,
    [data-testid="stMainBlockContainer"] .st-key-f3 button p,
    [data-testid="stMainBlockContainer"] .st-key-f4 button p {
        color: white !important;
        -webkit-text-fill-color: white !important;
    }
    """.replace("{home_text}", home_text)
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    about_col, grid_col = st.columns([1, 2], gap="medium")

    with about_col:
        with st.container(border=True, key="about_box"):
            st.subheader("About Us")

            st.write(
                "Pharmacy and Personal Care (PPC) Ltd is the business-facing analytics division of "
                "BoschCard, Stellenbosch's student loyalty programme. We serve independent pharmacies, "
                "clinics and homeopathic or natural-health stores in Stellenbosch that want to meet "
                "student needs throughout the year, from flu season and exams to moving onto campus."
            )

            st.write(
                "Every BoschCard purchase generates anonymised transaction data. PPC turns that data "
                "into clear, visual insights, so you can plan around how students actually shop at "
                "your store rather than relying on general health trends."
            )
            
    with grid_col:
        row1 = st.columns(2)
        row2 = st.columns(2)

        if row1[0].button("Student Spending", key="f1", use_container_width=True):
            st.switch_page("pages/student_spending.py")
        if row1[1].button("Promotions and Pricing", key="f2", use_container_width=True):
            st.switch_page("pages/promo.py")
        if row2[0].button("Capacity Trends", key="f3", use_container_width=True):
            st.switch_page("pages/ops_hrs.py")
        if row2[1].button("Settings", key="f4", use_container_width=True):
            st.switch_page("pages/settings.py")

    with st.container(border=True, key="helps_box"):
            st.subheader("What PPC helps you do")
            st.markdown(
                "- **Understand student spending:** see who visits, how often, and how much they spend per visit, broken down by age and gender.\n"
                "- **Compare promotions:** see which discount periods drew the strongest student response in visits and spend.\n"
                "- **Make pricing decisions:** see how student response changes across 10%, 15% and 20% discounts, so you know how much to discount.\n"
                "- **Plan operating hours and capacity:** find your peak and off-peak times, weekday and weekend patterns, and exam-period spikes against the academic calendar.\n"
                "- **Explore future offerings:** get data-driven suggestions for extended hours, delivery and targeted student rewards."
            )

            st.markdown("#### Protecting student privacy")
            st.write(
                "All insights are reported for groups of students, never individuals. Any group with "
                "fewer than a set minimum number of contributing students is withheld rather than "
                "shown, so no individual student's purchases can be identified."
            )

home()