"""Phase 6: deployed dashboard + prediction app."""

import pickle
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import bi_analysis as bi  # noqa: E402

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "attrition_model.pkl"
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "cleaned.csv"
ENCODED_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "encoded.csv"

CATEGORICAL_OPTIONS = {
    "BusinessTravel": ["Non-Travel", "Travel_Rarely", "Travel_Frequently"],
    "Department": ["Human Resources", "Research & Development", "Sales"],
    "EducationField": ["Human Resources", "Life Sciences", "Marketing", "Medical", "Other", "Technical Degree"],
    "Gender": ["Female", "Male"],
    "JobRole": [
        "Healthcare Representative", "Human Resources", "Laboratory Technician",
        "Manager", "Manufacturing Director", "Research Director",
        "Research Scientist", "Sales Executive", "Sales Representative",
    ],
    "MaritalStatus": ["Divorced", "Married", "Single"],
    "OverTime": ["No", "Yes"],
}

st.set_page_config(page_title="Attrition Dashboard", layout="wide")
st.title("Employee Attrition Dashboard")


@st.cache_resource
def load_model(path=MODEL_PATH):
    with open(path, "rb") as f:
        return pickle.load(f)


@st.cache_data
def load_data(path=DATA_PATH):
    return pd.read_csv(path)


@st.cache_data
def load_median_row(path=ENCODED_DATA_PATH):
    """Median of each training feature, used as a sane default for fields the form doesn't ask about."""
    encoded = pd.read_csv(path).drop(columns=["Attrition"])
    return encoded.median()


def build_model_input(form_values, feature_columns, median_row):
    """Build a single-row model input: median defaults, overridden by form values."""
    row = median_row.to_dict()

    # Zero out all one-hot columns for the categorical fields the form controls,
    # so a stale median (e.g. majority class = 1) doesn't leak into non-selected categories.
    for field in CATEGORICAL_OPTIONS:
        for col in feature_columns:
            if col.startswith(f"{field}_"):
                row[col] = 0

    for key, value in form_values.items():
        if key in CATEGORICAL_OPTIONS:
            dummy_col = f"{key}_{value}"
            if dummy_col in row:
                row[dummy_col] = 1
            # else: value was the dropped baseline category (drop_first=True), leave at 0
        else:
            row[key] = value

    return pd.DataFrame([row], columns=feature_columns)


tab_bi, tab_predict = st.tabs(["BI Dashboard", "Predict Attrition"])

with tab_bi:
    df = load_data()

    st.subheader("Overall attrition rate")
    rate = (df["Attrition"] == "Yes").mean()
    st.metric("Attrition rate", f"{rate:.1%}")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Attrition by department")
        st.bar_chart(bi.attrition_by_department(df)["Yes"])

        st.subheader("Attrition by overtime")
        st.bar_chart(bi.attrition_by_overtime(df)["Yes"])

    with col2:
        st.subheader("Attrition by income bracket")
        income = bi.attrition_by_income_bracket(df)["Yes"]
        income.index = income.index.astype(str)
        st.bar_chart(income)

        st.subheader("Attrition by job satisfaction (1=low, 4=high)")
        st.bar_chart(bi.attrition_by_job_satisfaction(df)["Yes"])

    st.subheader("Correlation heatmap (numeric features)")
    fig, ax = plt.subplots(figsize=(12, 8))
    sns.heatmap(bi.numeric_correlation_matrix(df), cmap="coolwarm", center=0, ax=ax)
    st.pyplot(fig)

with tab_predict:
    st.write("Enter an employee's details to estimate attrition risk.")
    model = load_model()
    feature_columns = list(model.feature_names_in_)
    median_row = load_median_row()

    with st.form("prediction_form"):
        col1, col2, col3 = st.columns(3)

        with col1:
            age = st.number_input("Age", 18, 65, 30)
            distance = st.number_input("Distance from home (km)", 0, 30, 5)
            income = st.number_input("Monthly income", 1000, 20000, 5000, step=100)
            job_satisfaction = st.select_slider("Job satisfaction", [1, 2, 3, 4], value=3)
            years_at_company = st.number_input("Years at company", 0, 40, 3)

        with col2:
            department = st.selectbox("Department", CATEGORICAL_OPTIONS["Department"])
            job_role = st.selectbox("Job role", CATEGORICAL_OPTIONS["JobRole"])
            overtime = st.selectbox("OverTime", CATEGORICAL_OPTIONS["OverTime"])
            business_travel = st.selectbox("Business travel", CATEGORICAL_OPTIONS["BusinessTravel"])
            marital_status = st.selectbox("Marital status", CATEGORICAL_OPTIONS["MaritalStatus"])

        with col3:
            gender = st.selectbox("Gender", CATEGORICAL_OPTIONS["Gender"])
            education_field = st.selectbox("Education field", CATEGORICAL_OPTIONS["EducationField"])
            num_companies = st.number_input("Number of companies worked at", 0, 10, 1)
            work_life_balance = st.select_slider("Work-life balance", [1, 2, 3, 4], value=3)
            total_working_years = st.number_input("Total working years", 0, 40, 5)

        submitted = st.form_submit_button("Predict")

    if submitted:
        form_values = {
            "Age": age,
            "DistanceFromHome": distance,
            "MonthlyIncome": income,
            "JobSatisfaction": job_satisfaction,
            "YearsAtCompany": years_at_company,
            "Department": department,
            "JobRole": job_role,
            "OverTime": overtime,
            "BusinessTravel": business_travel,
            "MaritalStatus": marital_status,
            "Gender": gender,
            "EducationField": education_field,
            "NumCompaniesWorked": num_companies,
            "WorkLifeBalance": work_life_balance,
            "TotalWorkingYears": total_working_years,
        }

        X = build_model_input(form_values, feature_columns, median_row)
        prediction = model.predict(X)[0]
        probability = model.predict_proba(X)[0][1]

        if prediction == 1:
            st.error(f"At risk of leaving — estimated probability: {probability:.1%}")
        else:
            st.success(f"Likely to stay — estimated attrition probability: {probability:.1%}")
