"""SHAP-based explainability, layered on top of the already-trained, already-saved
models -- this module only ever reads a model + runs shap.TreeExplainer against it,
never retrains or modifies one.

Explains the deployed model only (Gradient Boosting): the "Compare both models"
feature elsewhere already covers Random Forest vs. Gradient Boosting at the
prediction level, and Random Forest's default (unrestricted-depth) trees make
shap.TreeExplainer noticeably slower (~17s for this dataset vs. ~0.2s for Gradient
Boosting) -- not worth it for a feature about explaining *the* decision, singular.

shap.TreeExplainer returns different units depending on the model:
- GradientBoostingClassifier: log-odds ("margin") space, one value per row.
  sigmoid(base_value + sum(shap_values)) == model.predict_proba()[1] (verified).
- RandomForestClassifier: probability space directly, one value per row per class.
  base_value[1] + sum(shap_values[:, 1]) == model.predict_proba()[1] (verified).
Both are normalized to probability-space here so the numbers shown are always
"percentage points of attrition risk," never raw log-odds.
"""

import numpy as np
import pandas as pd
import shap

from predict_utils import CATEGORICAL_OPTIONS


def _raw_field(column):
    for field in CATEGORICAL_OPTIONS:
        if column.startswith(f"{field}_"):
            return field
    return column


def _sigmoid(x):
    return 1 / (1 + np.exp(-x))


def get_explainer(model):
    return shap.TreeExplainer(model)


def _instance_shap_values(explainer, X_scaled):
    """One row in, returns (base_value, per_column_values, is_margin_space) all
    reduced to the attrition="Yes" class."""
    explanation = explainer(X_scaled)
    values = explanation.values[0]
    base_value = explanation.base_values[0]

    if values.ndim == 2:  # RandomForest-style: (n_features, n_classes), already probability space
        return float(base_value[1]), values[:, 1], False

    return float(base_value), values, True  # GradientBoosting-style: margin space


def explain_instance_shap(form_values, model, X_scaled, feature_columns, top_n=6):
    """Per-employee waterfall: a base rate, one step per top contributing raw field
    (in probability points, one-hot dummy columns summed back into their raw field),
    the remaining lower-ranked features bucketed into one "Other factors" step, and
    the final predicted probability. Every cumulative value is exact -- the last
    step always equals the model's own predict_proba, whichever unit space the
    model's raw SHAP output happened to be in.

    Only fields present in form_values can appear as an individual step -- the
    trained model also has fields the form never collects (e.g. DailyRate,
    StockOptionLevel, filled from the training median), and showing one of those
    as a top driver next to a blank/median value would be meaningless. Those
    always fold into "Other factors", never shown individually."""
    explainer = get_explainer(model)
    base_value, raw_values, is_margin_space = _instance_shap_values(explainer, X_scaled)

    per_field = {}
    for col, val in zip(feature_columns, raw_values):
        field = _raw_field(col)
        per_field[field] = per_field.get(field, 0.0) + float(val)

    explainable = {field: val for field, val in per_field.items() if field in form_values}
    unexplainable = {field: val for field, val in per_field.items() if field not in form_values}

    ranked = sorted(explainable.items(), key=lambda kv: abs(kv[1]), reverse=True)
    top, rest = ranked[:top_n], ranked[top_n:] + list(unexplainable.items())

    def to_probability(value):
        return _sigmoid(value) if is_margin_space else value

    running = base_value
    running_prob = to_probability(running)
    steps = []
    for field, val in top:
        running += val
        new_prob = to_probability(running)
        steps.append({
            "field": field,
            "value": form_values.get(field),
            "contribution": round(new_prob - running_prob, 4),
            "cumulative": round(new_prob, 4),
        })
        running_prob = new_prob

    if rest:
        running += sum(v for _, v in rest)
        new_prob = to_probability(running)
        steps.append({
            "field": f"Other factors ({len(rest)})",
            "value": None,
            "contribution": round(new_prob - running_prob, 4),
            "cumulative": round(new_prob, 4),
        })
        running_prob = new_prob

    return {
        "base_probability": round(to_probability(base_value), 4),
        "steps": steps,
        "final_probability": round(running_prob, 4),
    }


def global_shap_importance(model, X_scaled_sample, feature_columns, top_n=15):
    """Mean |SHAP value| per raw field across a sample of employees -- which factors
    the deployed model leans on most overall, not just for one prediction. One-hot
    dummy columns are summed (signed) back into their raw field *before* taking the
    absolute value and averaging, matching how explain_instance_shap() aggregates --
    summing already-absolute per-column means would overstate categorical fields."""
    explainer = get_explainer(model)
    explanation = explainer(X_scaled_sample)
    values = explanation.values
    if values.ndim == 3:
        values = values[:, :, 1]

    field_of = {col: _raw_field(col) for col in feature_columns}
    per_row = pd.DataFrame(values, columns=feature_columns)
    grouped = per_row.T.groupby(field_of).sum().T
    mean_abs = grouped.abs().mean(axis=0).sort_values(ascending=False)
    return [{"field": field, "mean_abs_shap": round(float(v), 4)} for field, v in mean_abs.head(top_n).items()]
