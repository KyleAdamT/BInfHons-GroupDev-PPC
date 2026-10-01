from pathlib import Path
import streamlit as st

st.set_page_config(layout="wide")

#prepare navigation bar with different pages depending on whether user is logged in or not
if st.session_state.get("logged_in", False):
    st.logo(str(Path(__file__).parent / "images" / "logo.png"), size="large")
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