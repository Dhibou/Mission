"""Prediction helpers shared by the Streamlit app and the local FastAPI demo."""

import pickle

import pandas as pd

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

# (min, max) for every numeric field the prediction form collects -- shared so the
# what-if sweep (and any caller) uses the same bounds the sliders themselves use.
NUMERIC_FIELD_RANGES = {
    "Age": (18, 65),
    "DistanceFromHome": (0, 30),
    "MonthlyIncome": (1000, 20000),
    "JobSatisfaction": (1, 4),
    "YearsAtCompany": (0, 40),
    "TotalWorkingYears": (0, 40),
    "NumCompaniesWorked": (0, 10),
    "WorkLifeBalance": (1, 4),
}


def load_model(path):
    with open(path, "rb") as f:
        return pickle.load(f)


def load_median_row(encoded_csv_path):
    """Median of each training feature, used as a sane default for fields a caller doesn't specify."""
    encoded = pd.read_csv(encoded_csv_path).drop(columns=["Attrition"])
    return encoded.median()


def build_model_input(form_values, feature_columns, median_row):
    """Build a single-row model input: median defaults, overridden by given values."""
    row = median_row.to_dict()

    # Zero out all one-hot columns for the categorical fields so a stale median
    # (e.g. majority class = 1) doesn't leak into non-selected categories.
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


def scale_model_input(X, scaler):
    """Apply the training-time StandardScaler to a model input built by
    build_model_input(), right before calling model.predict()/predict_proba() --
    explain_prediction() stays on the raw (unscaled) values, since those are what's
    shown to the user."""
    return pd.DataFrame(scaler.transform(X), columns=X.columns, index=X.index)


def load_reference_stats(cleaned_csv_path):
    """Typical value per raw field (median for numeric, mode for categorical), used to
    tell a caller whether a given prediction's inputs are above/below/typical."""
    df = pd.read_csv(cleaned_csv_path)
    stats = {}
    for col in df.columns:
        if col == "Attrition":
            continue
        if col in CATEGORICAL_OPTIONS:
            stats[col] = df[col].mode(dropna=True).iloc[0]
        elif pd.api.types.is_numeric_dtype(df[col]):
            stats[col] = float(df[col].median())
    return stats


def feature_importance_ranking(model, feature_columns):
    """The model's per-column importances, aggregated back to raw fields (one-hot
    dummy columns for a categorical field are summed into that field's total)."""
    raw_importance = {}
    for col, importance in zip(feature_columns, model.feature_importances_):
        raw_field = col
        for field in CATEGORICAL_OPTIONS:
            if col.startswith(f"{field}_"):
                raw_field = field
                break
        raw_importance[raw_field] = raw_importance.get(raw_field, 0.0) + float(importance)
    return sorted(raw_importance.items(), key=lambda kv: kv[1], reverse=True)


def explain_prediction(form_values, model, feature_columns, reference_stats, top_n=5):
    """Top fields the model relies on most, with each one's submitted value compared
    against the typical (median/mode) value across the training data.

    Only ranks fields present in form_values -- a field the caller doesn't collect
    (e.g. DailyRate, filled from the training median) can't be explained meaningfully."""
    full_ranking = feature_importance_ranking(model, feature_columns)
    ranking = [(field, importance) for field, importance in full_ranking if field in form_values][:top_n]
    explanation = []
    for field, importance in ranking:
        value = form_values.get(field)
        reference = reference_stats.get(field)
        comparison = None
        if field not in CATEGORICAL_OPTIONS and value is not None and reference is not None:
            if value > reference:
                comparison = "above_typical"
            elif value < reference:
                comparison = "below_typical"
            else:
                comparison = "typical"
        elif field in CATEGORICAL_OPTIONS and value is not None and reference is not None:
            comparison = "typical" if value == reference else "atypical"
        explanation.append({
            "field": field,
            "value": value,
            "importance": round(importance, 4),
            "reference": reference,
            "comparison": comparison,
        })
    return explanation


def predict_with_model(model, scaler, X):
    """Run one already-built model input through one model. Small enough to inline,
    but factored out so the single-model and both-models-compared code paths (API,
    Streamlit) call the exact same scaling + predict steps."""
    X_scaled = scale_model_input(X, scaler)
    prediction = "Yes" if model.predict(X_scaled)[0] == 1 else "No"
    probability = float(model.predict_proba(X_scaled)[0][1])
    return prediction, probability


def sensitivity_curve(form_values, field, model, scaler, feature_columns, median_row, steps=12):
    """Sweep one numeric field across its full range, holding every other submitted
    value fixed, and return the model's predicted probability at each point -- a
    "what happens if just this changes" curve for a single employee profile."""
    low, high = NUMERIC_FIELD_RANGES[field]
    span = high - low
    if span <= steps:
        candidate_values = list(range(int(low), int(high) + 1))
    else:
        step_size = span / (steps - 1)
        candidate_values = sorted({round(low + i * step_size) for i in range(steps)})

    curve = []
    for value in candidate_values:
        trial_values = {**form_values, field: value}
        X = build_model_input(trial_values, feature_columns, median_row)
        _, probability = predict_with_model(model, scaler, X)
        curve.append({"value": value, "probability": round(probability, 4)})
    return curve


def risk_leaderboard(model, scaler, encoded_df, cleaned_df, feature_columns, top_n=20):
    """Score every employee the dataset marks as not having left, rank by predicted
    attrition probability -- a watchlist of who the model is most worried about among
    people currently on the roster."""
    stayed_mask = encoded_df["Attrition"] == 0
    X = encoded_df.loc[stayed_mask, feature_columns]
    X_scaled = scale_model_input(X, scaler)
    probabilities = model.predict_proba(X_scaled)[:, 1]

    display_columns = ["Department", "JobRole", "Age", "MonthlyIncome", "YearsAtCompany", "OverTime"]
    result = cleaned_df.loc[stayed_mask, display_columns].copy()
    result["attrition_probability"] = probabilities.round(4)
    return result.sort_values("attrition_probability", ascending=False).head(top_n).reset_index(drop=True)


def department_risk_summary(model, scaler, encoded_df, cleaned_df, feature_columns):
    """Per department: the model's average predicted risk among currently-employed
    staff, next to the historical actual attrition rate over everyone (leavers
    included) -- lets a forward-looking prediction be read against the backward-looking
    BI number for the same department."""
    stayed_mask = encoded_df["Attrition"] == 0
    X = encoded_df.loc[stayed_mask, feature_columns]
    X_scaled = scale_model_input(X, scaler)
    probabilities = model.predict_proba(X_scaled)[:, 1]

    predicted = cleaned_df.loc[stayed_mask, ["Department"]].copy()
    predicted["probability"] = probabilities
    predicted_by_dept = predicted.groupby("Department")["probability"].mean()

    historical_by_dept = (cleaned_df["Attrition"] == "Yes").groupby(cleaned_df["Department"]).mean()

    summary = pd.DataFrame({
        "predicted_risk": predicted_by_dept,
        "historical_attrition_rate": historical_by_dept,
    }).round(4).reset_index()
    return summary.sort_values("predicted_risk", ascending=False).reset_index(drop=True)


# Only fields HR can actually act on -- e.g. Age or NumCompaniesWorked might rank high
# in explain_prediction(), but "make them older" isn't a recommendation. Keyed by
# (field, comparison) since the direction of "bad" isn't the same for every field.
RETENTION_RECOMMENDATIONS = {
    ("OverTime", "atypical"):
        "Works overtime, which is linked to roughly 3x higher attrition risk in this dataset -- "
        "consider redistributing workload or compensating for the extra hours.",
    ("MonthlyIncome", "below_typical"):
        "Income is below the typical employee's -- a compensation review may reduce flight risk, "
        "especially combined with other risk factors above.",
    ("JobSatisfaction", "below_typical"):
        "Job satisfaction is below typical -- a 1:1 about role fit, growth, or recognition may help.",
    ("WorkLifeBalance", "below_typical"):
        "Work-life balance is below typical -- consider flexible scheduling or a workload review.",
    ("DistanceFromHome", "above_typical"):
        "Commutes further than typical -- remote or hybrid flexibility could reduce the burden.",
    ("BusinessTravel", "atypical"):
        "Travels more than typical for their role -- reducing travel frequency, where possible, may help.",
}


def retention_recommendations(top_factors):
    """Turn explain_prediction()'s top factors into concrete HR actions, for the
    subset of factors that are actually within HR's control. Structural/demographic
    factors (age, tenure, past job history, role, department, ...) are deliberately
    left out -- they can show up as top drivers without there being a sane action to
    suggest for them."""
    return [
        RETENTION_RECOMMENDATIONS[(factor["field"], factor["comparison"])]
        for factor in top_factors
        if (factor["field"], factor["comparison"]) in RETENTION_RECOMMENDATIONS
    ]
