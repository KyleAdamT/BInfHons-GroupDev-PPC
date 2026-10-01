import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from ui import page_header, render_disclaimer, set_page

# setup_page("Discount Performance Analysis")

# BRACKETS = ["0-10%", "10-25%","25-50%", "50%+"]
# COLOURS = ['#aae2f1', '#6fbbdb', '#1f5f99','#ff5757']
# GREY = '#9f9690'

# @st.cache_data
# def load_data() -> pd.DataFrame:
#     #TODO: replace a real query connection in db.py
#     # Must return: dates as the index, coloumns "Baseline" + one per bracket.
#     rng = np.random.default_rng(42)
#     month = pd.date_range("2024-01-01", periods=24, freq="MS")
#     data = {"Baseline": 100 + np.cumsum(rng.normal(0.3, 1, 24))}
#     for i, name in enumerate(BRACKETS)