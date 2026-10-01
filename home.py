import streamlit as st

# ---------- Pages ----------
def home():
    st.title("Welcome to PPC")

    # Make the buttons big, block-like and grey, like the wireframe
    st.markdown(
        """
        <style>
        div.stButton > button {
            height: 160px;
            font-size: 1.4rem;
            font-weight: 700;
            background-color: #D9D9D9;
            color: black;
            border: none;
            border-radius: 4px;
        }
        div.stButton > button:hover {
            background-color: #BDBDBD;
            color: black;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    about_col, grid_col = st.columns([1, 3], gap="large")

    # Left: About Us panel
    with about_col:
        with st.container(border=True, height=360):
            st.subheader("About Us")
            st.write("PPC Ltd. ...your company description here...")

    # Right: 2x2 grid of feature blocks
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


# ---------- Navigation ----------
pages = [
    st.Page(home, title="Home", icon=":material/home:", default=True),
    st.Page("pages/student_spending.py", title="Spending"),
    st.Page("pages/promo.py", title="Promotions"),
    st.Page("pages/ops_hrs.py", title="Demand"),
    #st.Page("pages/settings.py", title="Settings"),
]

nav = st.navigation(pages, position="top")  # top bar like your wireframe
nav.run()