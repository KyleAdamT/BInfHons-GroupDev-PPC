import streamlit as st

pages = [
    st.Page("log_in.py", title="Log In"),
    st.Page("home.py", title="Home"),
]

st.navigation(pages).run()