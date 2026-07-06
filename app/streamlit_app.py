"""Phase 6: deployed dashboard + prediction app."""

import pickle

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Attrition Dashboard", layout="wide")

st.title("Employee Attrition Dashboard")


@st.cache_resource
def load_model(path="models/attrition_model.pkl"):
    with open(path, "rb") as f:
        return pickle.load(f)


st.write("Prediction and BI dashboard goes here.")
