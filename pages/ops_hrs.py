from datetime import timedelta

import pandas as pd
import streamlit as st

from db import PPC_STUDENTS, PPC_TRANSACTIONS
from ui import page_header, render_disclaimer, setup_page, sidebar_date_filter

page_header("Demand")
setup_page("Demand")

#normalisation?
TZ = "Africa/Johannesburg"

def normalise_gender(value):
    s = str(value or "").strip().lower()
    if s[:1] in ("f", "g"):
        return "Girls"
    if s[:1] in ("m", "b"):
        return "Boys"
    return None

@st.cache_data(ttl=600, show_spinner="Loading transactions...")
def load_data() -> pd.DataFrame:
    students = pd.DataFrame(PPC_STUDENTS.data)[["id_number", "gender"]]
    transactions = pd.DataFrame(PPC_TRANSACTIONS.data)[["transaction_id", "student_id", "datetime"]]
    df = transactions.merge(students, left_on="student_id", right_on="id_number", how="inner")
    df["datetime"] = (
        pd.to_datetime(df["datetime"], utc=True).dt.tz_convert(TZ).dt.tz_localize(None)
    )
    df["gender"] = df["gender"].map(normalise_gender)
    return df.dropna(subset=["gender", "datetime"])

#Filter reqirements 
df = load_data()

DATA_MIN = df["datetime"].min().date()
DATA_MAX = df["datetime"].max().date()

range_start, range_end, view_by = sidebar_date_filter(DATA_MIN, DATA_MAX)
in_range = df[(df["datetime"] >= range_start) & (df["datetime"] < range_end)].copy()

render_disclaimer()
