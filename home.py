import streamlit as st

c = st.container()

def f1():
    c.write("Student Spending")
    c.button("pages/student_spending.py")

def f2():
    c.write("Promotion Analysis")
    c.button("pages/promo.py")

def f3():
    c.write("Seasonal Demand")
    c.button("pages/ops_hrs.py")

def home():
    st.title("Welcome to PPC")
    
        

pages = [
    st.Page(home, title="home", icon=":material/home:"),
    st.Page("pages/student_spending.py", title="Spending"),
    st.Page("pages/promo.py", title="Promotions"),
    st.Page("pages/ops_hrs.py", title="Demand"),
]
