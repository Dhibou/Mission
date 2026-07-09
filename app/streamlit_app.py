"""Phase 6: deployed dashboard + prediction app, with role-based login."""

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from predict_utils import (  # noqa: E402
    CATEGORICAL_OPTIONS,
    NUMERIC_FIELD_RANGES,
    build_model_input,
    department_risk_summary,
    explain_prediction,
    load_median_row,
    load_model,
    load_reference_stats,
    predict_with_model,
    retention_recommendations,
    risk_leaderboard,
    scale_model_input,
    sensitivity_curve,
)
from shap_utils import explain_instance_shap, global_shap_importance  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "attrition_model.pkl"
SCALER_PATH = ROOT / "models" / "scaler.pkl"
METRICS_PATH = ROOT / "models" / "metrics.json"
DATA_PATH = ROOT / "data" / "processed" / "cleaned.csv"
ENCODED_DATA_PATH = ROOT / "data" / "processed" / "encoded.csv"

COMPARISON_LABELS = {
    "above_typical": "above typical",
    "below_typical": "below typical",
    "typical": "typical",
    "atypical": "less common",
}

FIELD_LABELS = {
    "MonthlyIncome": "Monthly income",
    "TotalWorkingYears": "Total working years",
    "YearsAtCompany": "Years at company",
    "JobRole": "Job role",
    "EducationField": "Education field",
    "BusinessTravel": "Business travel",
    "MaritalStatus": "Marital status",
    "NumCompaniesWorked": "Companies worked at",
    "DistanceFromHome": "Distance from home",
    "JobSatisfaction": "Job satisfaction",
    "WorkLifeBalance": "Work-life balance",
    "OverTime": "Overtime",
    # Fields the model was trained on but the Predict form doesn't collect -- these
    # can still surface in the *global* SHAP importance view (dataset-wide, not
    # tied to one incomplete profile), so they need labels too.
    "StockOptionLevel": "Stock option level",
    "DailyRate": "Daily rate",
    "HourlyRate": "Hourly rate",
    "MonthlyRate": "Monthly rate",
    "PercentSalaryHike": "Percent salary hike",
    "PerformanceRating": "Performance rating",
    "EnvironmentSatisfaction": "Environment satisfaction",
    "JobInvolvement": "Job involvement",
    "JobLevel": "Job level",
    "Education": "Education",
    "RelationshipSatisfaction": "Relationship satisfaction",
    "TrainingTimesLastYear": "Training times last year",
    "YearsInCurrentRole": "Years in current role",
    "YearsSinceLastPromotion": "Years since last promotion",
    "YearsWithCurrManager": "Years with current manager",
}

MODEL_DISPLAY_NAMES = {
    "random_forest": "Random Forest",
    "gradient_boosting": "Gradient Boosting",
}

# Demo credentials only, for the purposes of this academic project -- not real auth.
USERS = {
    "hr_manager": {"password": "hr2026", "role": "HR Manager"},
    "analyst": {"password": "analyst2026", "role": "Data Analyst"},
    "admin": {"password": "admin2026", "role": "Admin"},
}

st.set_page_config(page_title="Attrition Dashboard", layout="wide")


@st.cache_resource
def get_model(path=MODEL_PATH):
    return load_model(path)


@st.cache_resource
def get_scaler(path=SCALER_PATH):
    return load_model(path)


@st.cache_data
def get_median_row(path=ENCODED_DATA_PATH):
    return load_median_row(path)


@st.cache_data
def get_reference_stats(path=DATA_PATH):
    return load_reference_stats(path)


@st.cache_resource
def get_all_models():
    return {
        "random_forest": load_model(ROOT / "models" / "attrition_model_random_forest.pkl"),
        "gradient_boosting": load_model(ROOT / "models" / "attrition_model_gradient_boosting.pkl"),
    }


@st.cache_data
def get_encoded_df(path=ENCODED_DATA_PATH):
    return pd.read_csv(path)


@st.cache_data
def get_cleaned_df(path=DATA_PATH):
    return pd.read_csv(path)


def get_selected_model_name():
    if not METRICS_PATH.exists():
        return None
    with open(METRICS_PATH) as f:
        return json.load(f)["selected_model"]


@st.cache_data
def get_global_shap_importance():
    """Deployed model only, computed once per session -- see shap_utils.py for why
    Random Forest is excluded (its unrestricted-depth trees make this ~100x slower)."""
    model = get_model()
    scaler = get_scaler()
    feature_columns = list(model.feature_names_in_)
    encoded_df = get_encoded_df()
    X_scaled = scale_model_input(encoded_df[feature_columns], scaler)
    return global_shap_importance(model, X_scaled, feature_columns)


def render_shap_waterfall(result):
    """Horizontal waterfall in probability points: starts at the base rate, one bar
    per contributing field (red = increases risk, green = decreases it), landing
    exactly on the model's own predicted probability."""
    labels = ["Base rate"] + [FIELD_LABELS.get(s["field"], s["field"]) for s in result["steps"]]
    fig, ax = plt.subplots(figsize=(7, 0.45 * len(labels) + 1))

    prev = result["base_probability"]
    ax.barh(0, prev, color="#9CA3AF", height=0.6)
    ax.text(prev + 0.01, 0, f"{prev:.1%}", va="center", fontsize=9)

    for i, step in enumerate(result["steps"], start=1):
        new_val = step["cumulative"]
        color = "#DC2626" if step["contribution"] > 0 else "#16A34A"
        ax.barh(i, abs(new_val - prev), left=min(prev, new_val), color=color, height=0.6)
        sign = "+" if step["contribution"] > 0 else ""
        ax.text(
            max(prev, new_val) + 0.01, i,
            f"{sign}{step['contribution']:.1%} → {new_val:.1%}",
            va="center", fontsize=9,
        )
        prev = new_val

    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("Attrition probability")
    ax.set_xlim(0, min(1.25, max(1.0, prev + 0.2)))
    ax.axvline(result["final_probability"], color="black", linestyle="--", linewidth=1)
    fig.tight_layout()
    return fig


def login_screen():
    st.title("Employee Attrition Dashboard")
    st.subheader("Log in")

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")

    if submitted:
        user = USERS.get(username)
        if user and user["password"] == password:
            st.session_state["username"] = username
            st.session_state["role"] = user["role"]
            st.rerun()
        else:
            st.error("Invalid username or password.")

    st.caption(
        "Demo accounts (username / password): "
        "hr_manager / hr2026 · analyst / analyst2026 · admin / admin2026"
    )


def render_powerbi_notice():
    st.write(
        "BI exploration has moved from this app to **Power BI**, connected to a proper "
        "star-schema data warehouse built from the same dataset via an ETL pipeline."
    )
    st.subheader("ETL pipeline (`src/build_warehouse.py`)")
    st.write(
        "- **Extract** — reads the Phase 3 cleaned dataset, assigns each employee a surrogate `EmployeeKey`.\n"
        "- **Transform** — splits it into a star schema: `FactAttrition` (measures + foreign keys) plus "
        "one dimension table per categorical attribute (`DimDepartment`, `DimJobRole`, `DimEducationField`, "
        "`DimMaritalStatus`, `DimGender`, `DimBusinessTravel`).\n"
        "- **Load** — writes a `StagingEmployee` table (the extracted data, flat, pre-transform) plus the "
        "full star schema into the warehouse."
    )
    st.subheader("Data warehouse")
    st.write(
        "Written to **PostgreSQL** (database `attrition_dw`, running locally), with a flat CSV copy of "
        "every table also written to `data/warehouse/csv/` as a convenient backup."
    )
    st.subheader("Connect Power BI")
    st.write(
        "See `reports/powerbi_guide.md` for full step-by-step instructions (Get Data → PostgreSQL "
        "database, building the relationships, and suggested visuals)."
    )


def render_predict_tab():
    st.write("Enter an employee's details to estimate attrition risk.")
    model = get_model()
    scaler = get_scaler()
    feature_columns = list(model.feature_names_in_)
    median_row = get_median_row()
    reference_stats = get_reference_stats()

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
        st.session_state["predict_form_values"] = {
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

    form_values = st.session_state.get("predict_form_values")
    if not form_values:
        return

    X = build_model_input(form_values, feature_columns, median_row)
    prediction, probability = predict_with_model(model, scaler, X)

    if prediction == "Yes":
        st.error(f"At risk of leaving — estimated probability: {probability:.1%}")
    else:
        st.success(f"Likely to stay — estimated attrition probability: {probability:.1%}")

    st.write("**Top factors behind this prediction**")
    st.caption("The fields the model relies on most, and how this employee's values compare to the typical (median/most common) employee.")
    top_factors = explain_prediction(form_values, model, feature_columns, reference_stats)
    for factor in top_factors:
        note = COMPARISON_LABELS.get(factor["comparison"], "")
        label = FIELD_LABELS.get(factor["field"], factor["field"])
        st.write(
            f"- **{label}**: {factor['value']}"
            + (f" ({note}, typical: {factor['reference']})" if note else "")
            + f" — model weight {factor['importance']:.1%}"
        )

    st.write("**Why? (SHAP breakdown)**")
    st.caption(
        "How the deployed model actually arrived at this number, feature by feature -- starting from the "
        "average employee's risk and adding/subtracting each field's exact contribution until it lands on "
        "the prediction above. Red pushes risk up, green pulls it down."
    )
    X_scaled = scale_model_input(X, scaler)
    shap_result = explain_instance_shap(form_values, model, X_scaled, feature_columns)
    st.pyplot(render_shap_waterfall(shap_result), use_container_width=False)

    if prediction == "Yes":
        st.write("**Retention recommendations**")
        recommendations = retention_recommendations(top_factors)
        if recommendations:
            st.caption("Actions within HR's control, drawn from the top factors above -- structural ones (age, tenure, role, ...) are left out since there's no real action to suggest for those.")
            for recommendation in recommendations:
                st.write(f"- {recommendation}")
        else:
            st.caption(
                "None of this profile's top factors are directly actionable by HR (e.g. age, tenure, "
                "job history) -- the risk here looks structural rather than something a policy change would fix."
            )

    st.divider()
    st.write("**Compare both models on this profile**")
    if st.checkbox("Show Random Forest vs. Gradient Boosting side by side", key="show_compare"):
        selected_name = get_selected_model_name()
        cols = st.columns(2)
        predictions = {}
        for col, (name, candidate) in zip(cols, get_all_models().items()):
            candidate_pred, candidate_proba = predict_with_model(candidate, scaler, X)
            predictions[name] = candidate_pred
            with col:
                label = MODEL_DISPLAY_NAMES[name]
                st.markdown(f"**{label}**" + (" — deployed ✅" if name == selected_name else ""))
                if candidate_pred == "Yes":
                    st.error(f"At risk — {candidate_proba:.1%}")
                else:
                    st.success(f"Likely to stay — {candidate_proba:.1%}")
        if len(set(predictions.values())) == 1:
            st.info("Both models agree on this profile.")
        else:
            st.warning("The two models disagree on this profile — a sign this employee is a borderline case.")

    st.divider()
    st.write("**What-if analysis**")
    st.caption("See how the risk changes as one field varies, with everything else about this profile held fixed.")
    whatif_field = st.selectbox(
        "Field to vary",
        list(NUMERIC_FIELD_RANGES.keys()),
        format_func=lambda f: FIELD_LABELS.get(f, f),
        key="whatif_field",
    )
    if st.button("Show sensitivity curve"):
        curve = sensitivity_curve(form_values, whatif_field, model, scaler, feature_columns, median_row)
        curve_df = pd.DataFrame(curve).set_index("value")
        st.line_chart(curve_df["probability"])
        field_label = FIELD_LABELS.get(whatif_field, whatif_field)
        st.caption(
            f"At this profile's submitted value ({field_label} = {form_values[whatif_field]}): {probability:.1%} risk. "
            f"The curve shows what the model would predict if only {field_label} were different."
        )

    st.divider()
    with st.expander("Global feature importance (SHAP, across all employees)"):
        st.caption(
            "Not specific to this employee -- the average |SHAP impact| of each field across every "
            "employee in the dataset, i.e. what the deployed model leans on most overall."
        )
        global_importance = get_global_shap_importance()
        chart_data = pd.Series(
            {FIELD_LABELS.get(row["field"], row["field"]): row["mean_abs_shap"] for row in global_importance}
        ).sort_values(ascending=True)
        st.bar_chart(chart_data, horizontal=True, sort=False)


def render_risk_leaderboard():
    model = get_model()
    scaler = get_scaler()
    feature_columns = list(model.feature_names_in_)
    encoded_df = get_encoded_df()
    cleaned_df = get_cleaned_df()

    st.subheader("Risk by department")
    st.caption(
        "The deployed model's average predicted risk among currently-employed staff (`Attrition = No`), "
        "next to the historical actual attrition rate for that department (leavers included) -- a forward-"
        "looking number next to the backward-looking one from the BI side."
    )
    summary = department_risk_summary(model, scaler, encoded_df, cleaned_df, feature_columns)
    summary_chart = summary.rename(columns={
        "predicted_risk": "Predicted risk (current staff)",
        "historical_attrition_rate": "Historical attrition rate",
    }).set_index("Department")
    st.bar_chart(summary_chart, stack=False)

    st.divider()
    st.subheader("Individual watchlist")
    st.write(
        "The deployed model's highest-risk employees among those the dataset marks as still "
        "on the roster (`Attrition = No`) — a watchlist, not a prediction about people who already left."
    )
    top_n = st.slider("How many employees to show", 5, 50, 20)
    board = risk_leaderboard(model, scaler, encoded_df, cleaned_df, feature_columns, top_n=top_n)
    board = board.rename(columns={
        "JobRole": "Job Role",
        "MonthlyIncome": "Monthly Income",
        "YearsAtCompany": "Years At Company",
        "OverTime": "Over Time",
        "attrition_probability": "Attrition Risk",
    })
    st.dataframe(
        board.style.format({"Attrition Risk": "{:.1%}"}).background_gradient(subset=["Attrition Risk"], cmap="Reds"),
        use_container_width=True,
        hide_index=True,
    )


def render_model_metrics():
    st.subheader("Model comparison (held-out test set)")

    if not METRICS_PATH.exists():
        st.warning("No metrics.json found — run `py src/train_model.py` to generate it.")
        return

    with open(METRICS_PATH) as f:
        data = json.load(f)

    selected = data["selected_model"]
    st.success(f"**Deployed model: {MODEL_DISPLAY_NAMES.get(selected, selected)}** — {data['selection_reason']}")

    columns = st.columns(len(data["models"]))
    for col, (name, metrics) in zip(columns, data["models"].items()):
        with col:
            label = MODEL_DISPLAY_NAMES.get(name, name)
            st.markdown(f"#### {label}" + (" ✅" if name == selected else ""))
            st.metric("Accuracy", f"{metrics['accuracy']:.1%}")
            st.metric("Precision (Yes)", f"{metrics['precision']:.1%}")
            st.metric("Recall (Yes)", f"{metrics['recall']:.1%}")
            st.metric("F1 (Yes)", f"{metrics['f1']:.1%}")
            st.caption("Confusion matrix (rows: actual, columns: predicted; order No, Yes)")
            st.table(pd.DataFrame(
                metrics["confusion_matrix"],
                index=["Actual: No", "Actual: Yes"],
                columns=["Predicted: No", "Predicted: Yes"],
            ))

    st.caption(
        "Recall on the 'Yes' (attrition) class is the metric that matters most for this "
        "business problem — see reports/report.md."
    )


# --- Login gate ---
if "role" not in st.session_state:
    login_screen()
    st.stop()

role = st.session_state["role"]

st.sidebar.write(f"Logged in as **{st.session_state['username']}** ({role})")
if st.sidebar.button("Log out"):
    st.session_state.pop("username", None)
    st.session_state.pop("role", None)
    st.rerun()

st.title("Employee Attrition Dashboard")

# --- Role-based layout ---
if role == "HR Manager":
    tab_predict, tab_leaderboard, tab_bi = st.tabs(["Predict Attrition", "Risk Leaderboard", "BI & Data Warehouse"])
    with tab_predict:
        render_predict_tab()
    with tab_leaderboard:
        render_risk_leaderboard()
    with tab_bi:
        render_powerbi_notice()

elif role == "Data Analyst":
    st.header("BI & Data Warehouse")
    render_powerbi_notice()

elif role == "Admin":
    tab_predict, tab_leaderboard, tab_metrics, tab_bi = st.tabs(
        ["Predict Attrition", "Risk Leaderboard", "Model Metrics", "BI & Data Warehouse"]
    )
    with tab_predict:
        render_predict_tab()
    with tab_leaderboard:
        render_risk_leaderboard()
    with tab_metrics:
        render_model_metrics()
    with tab_bi:
        render_powerbi_notice()
