"""Local-only FastAPI demo exposing the BI aggregations and the attrition model as REST endpoints.

Not part of the deployed Streamlit app (which imports the same logic directly, in-process).
This is a bonus exploration tool: run it locally with

    py -m uvicorn api.main:app --reload

then open http://127.0.0.1:8000/docs for interactive Swagger docs.
"""

import json
import sys
from pathlib import Path
from typing import Any, Literal, Optional

import pandas as pd
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import bi_analysis as bi  # noqa: E402
from predict_utils import (  # noqa: E402
    NUMERIC_FIELD_RANGES,
    build_model_input,
    explain_prediction,
    load_median_row,
    load_model,
    load_reference_stats,
    predict_with_model,
    risk_leaderboard,
    scale_model_input,
    sensitivity_curve,
)
from shap_utils import explain_instance_shap, global_shap_importance  # noqa: E402

MODEL_PATH = ROOT / "models" / "attrition_model.pkl"
SCALER_PATH = ROOT / "models" / "scaler.pkl"
METRICS_PATH = ROOT / "models" / "metrics.json"
CLEANED_DATA_PATH = ROOT / "data" / "processed" / "cleaned.csv"
ENCODED_DATA_PATH = ROOT / "data" / "processed" / "encoded.csv"

MODEL_DISPLAY_NAMES = {
    "random_forest": "Random Forest",
    "gradient_boosting": "Gradient Boosting",
}

Comparison = Literal["above_typical", "below_typical", "typical", "atypical", None]

app = FastAPI(
    title="HR Attrition API",
    description="BI aggregations + attrition prediction for the HR Attrition project (local exploration only).",
)

# Local-only demo: allow the local React dev server (Vite default port) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_model = load_model(MODEL_PATH)
_scaler = load_model(SCALER_PATH)
_feature_columns = list(_model.feature_names_in_)
_median_row = load_median_row(ENCODED_DATA_PATH)
_reference_stats = load_reference_stats(CLEANED_DATA_PATH)
_df = pd.read_csv(CLEANED_DATA_PATH)
_encoded_df = pd.read_csv(ENCODED_DATA_PATH)

_models = {
    "random_forest": load_model(ROOT / "models" / "attrition_model_random_forest.pkl"),
    "gradient_boosting": load_model(ROOT / "models" / "attrition_model_gradient_boosting.pkl"),
}

# Computed once at startup (deployed model only -- Random Forest's unrestricted-depth
# trees make shap.TreeExplainer far slower, not worth it for a global overview).
_global_shap = global_shap_importance(_model, scale_model_input(_encoded_df[_feature_columns], _scaler), _feature_columns)


class PredictionRequest(BaseModel):
    Age: int
    DistanceFromHome: int
    MonthlyIncome: int
    JobSatisfaction: Literal[1, 2, 3, 4]
    YearsAtCompany: int
    Department: Literal["Human Resources", "Research & Development", "Sales"]
    JobRole: str
    OverTime: Literal["No", "Yes"]
    BusinessTravel: Literal["Non-Travel", "Travel_Rarely", "Travel_Frequently"]
    MaritalStatus: Literal["Divorced", "Married", "Single"]
    Gender: Literal["Female", "Male"]
    EducationField: str
    NumCompaniesWorked: int
    WorkLifeBalance: Literal[1, 2, 3, 4]
    TotalWorkingYears: int


class TopFactor(BaseModel):
    field: str
    value: Any
    importance: float
    reference: Any
    comparison: Comparison


class PredictionResponse(BaseModel):
    prediction: Literal["Yes", "No"]
    attrition_probability: float
    top_factors: list[TopFactor]


class ModelPrediction(BaseModel):
    model: str
    prediction: Literal["Yes", "No"]
    attrition_probability: float
    top_factors: list[TopFactor]


class CompareResponse(BaseModel):
    models: dict[str, ModelPrediction]
    agree: bool


NumericField = Literal[tuple(NUMERIC_FIELD_RANGES.keys())]


class WhatIfRequest(PredictionRequest):
    field: NumericField


class WhatIfPoint(BaseModel):
    value: float
    probability: float


class WhatIfResponse(BaseModel):
    field: str
    current_value: float
    current_probability: float
    curve: list[WhatIfPoint]


class ShapStep(BaseModel):
    field: str
    value: Any
    contribution: float
    cumulative: float


class ShapWaterfallResponse(BaseModel):
    base_probability: float
    steps: list[ShapStep]
    final_probability: float


class GlobalShapEntry(BaseModel):
    field: str
    mean_abs_shap: float


class LeaderboardEntry(BaseModel):
    rank: int
    department: str
    job_role: str
    age: int
    monthly_income: int
    years_at_company: int
    over_time: str
    attrition_probability: float


def _filtered_df(departments: Optional[list[str]], age_min: Optional[int], age_max: Optional[int]):
    df = _df
    if departments:
        df = df[df["Department"].isin(departments)]
    if age_min is not None:
        df = df[df["Age"] >= age_min]
    if age_max is not None:
        df = df[df["Age"] <= age_max]
    return df


DeptFilter = Query(default=None, description="Repeat to filter by one or more departments")
AgeMinFilter = Query(default=None, ge=18, le=65)
AgeMaxFilter = Query(default=None, ge=18, le=65)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/meta/departments")
def departments():
    return sorted(_df["Department"].unique().tolist())


@app.get("/meta/age-range")
def age_range():
    return {"min": int(_df["Age"].min()), "max": int(_df["Age"].max())}


@app.get("/bi/attrition-rate")
def attrition_rate(department: Optional[list[str]] = DeptFilter, age_min: Optional[int] = AgeMinFilter, age_max: Optional[int] = AgeMaxFilter):
    df = _filtered_df(department, age_min, age_max)
    if df.empty:
        return {"attrition_rate": 0.0, "n_employees": 0}
    rate = (df["Attrition"] == "Yes").mean()
    return {"attrition_rate": round(float(rate), 4), "n_employees": len(df)}


@app.get("/bi/by-department")
def by_department(age_min: Optional[int] = AgeMinFilter, age_max: Optional[int] = AgeMaxFilter):
    df = _filtered_df(None, age_min, age_max)
    if df.empty:
        return {}
    result = bi.attrition_by_department(df)["Yes"]
    return result.round(4).to_dict()


@app.get("/bi/by-overtime")
def by_overtime(department: Optional[list[str]] = DeptFilter, age_min: Optional[int] = AgeMinFilter, age_max: Optional[int] = AgeMaxFilter):
    df = _filtered_df(department, age_min, age_max)
    if df.empty:
        return {}
    result = bi.attrition_by_overtime(df)["Yes"]
    return result.round(4).to_dict()


@app.get("/bi/by-income")
def by_income(department: Optional[list[str]] = DeptFilter, age_min: Optional[int] = AgeMinFilter, age_max: Optional[int] = AgeMaxFilter):
    df = _filtered_df(department, age_min, age_max)
    if df.empty:
        return {}
    result = bi.attrition_by_income_bracket(df)["Yes"]
    return {str(k): round(v, 4) for k, v in result.to_dict().items()}


@app.get("/bi/by-job-satisfaction")
def by_job_satisfaction(department: Optional[list[str]] = DeptFilter, age_min: Optional[int] = AgeMinFilter, age_max: Optional[int] = AgeMaxFilter):
    df = _filtered_df(department, age_min, age_max)
    if df.empty:
        return {}
    result = bi.attrition_by_job_satisfaction(df)["Yes"]
    return result.round(4).to_dict()


@app.get("/bi/by-distance")
def by_distance(department: Optional[list[str]] = DeptFilter, age_min: Optional[int] = AgeMinFilter, age_max: Optional[int] = AgeMaxFilter):
    df = _filtered_df(department, age_min, age_max)
    if df.empty:
        return {}
    result = bi.attrition_by_distance(df)["Yes"]
    return {str(k): round(v, 4) for k, v in result.to_dict().items()}


@app.get("/bi/correlation")
def correlation(department: Optional[list[str]] = DeptFilter, age_min: Optional[int] = AgeMinFilter, age_max: Optional[int] = AgeMaxFilter):
    df = _filtered_df(department, age_min, age_max)
    if df.empty:
        return {}
    corr = bi.numeric_correlation_matrix(df)
    return {col: corr[col].round(4).to_dict() for col in corr.columns}


@app.get("/metrics")
def metrics():
    if not METRICS_PATH.exists():
        return {"error": "metrics.json not found -- run: py src/train_model.py"}
    with open(METRICS_PATH) as f:
        return json.load(f)


@app.post("/predict", response_model=PredictionResponse)
def predict(req: PredictionRequest):
    form_values = req.model_dump()
    X = build_model_input(form_values, _feature_columns, _median_row)
    prediction, probability = predict_with_model(_model, _scaler, X)
    top_factors = explain_prediction(form_values, _model, _feature_columns, _reference_stats)
    return PredictionResponse(
        prediction=prediction,
        attrition_probability=round(probability, 4),
        top_factors=top_factors,
    )


@app.post("/predict/compare", response_model=CompareResponse)
def predict_compare(req: PredictionRequest):
    """Same profile, run through both candidate models -- for the "do the two
    models agree" comparison view."""
    form_values = req.model_dump()
    X = build_model_input(form_values, _feature_columns, _median_row)

    results = {}
    for name, model in _models.items():
        prediction, probability = predict_with_model(model, _scaler, X)
        results[name] = ModelPrediction(
            model=MODEL_DISPLAY_NAMES[name],
            prediction=prediction,
            attrition_probability=round(probability, 4),
            top_factors=explain_prediction(form_values, model, _feature_columns, _reference_stats),
        )

    agree = len({r.prediction for r in results.values()}) == 1
    return CompareResponse(models=results, agree=agree)


@app.post("/predict/whatif", response_model=WhatIfResponse)
def predict_whatif(req: WhatIfRequest):
    """Sweep one numeric field across its range for this profile, deployed model only."""
    form_values = req.model_dump(exclude={"field"})
    X = build_model_input(form_values, _feature_columns, _median_row)
    _, current_probability = predict_with_model(_model, _scaler, X)
    curve = sensitivity_curve(form_values, req.field, _model, _scaler, _feature_columns, _median_row)
    return WhatIfResponse(
        field=req.field,
        current_value=form_values[req.field],
        current_probability=round(current_probability, 4),
        curve=curve,
    )


@app.post("/predict/shap", response_model=ShapWaterfallResponse)
def predict_shap(req: PredictionRequest):
    """SHAP waterfall for this employee, deployed model only -- see shap_utils.py
    for why (and for the exact-sum-to-predict_proba guarantee)."""
    form_values = req.model_dump()
    X = build_model_input(form_values, _feature_columns, _median_row)
    X_scaled = scale_model_input(X, _scaler)
    result = explain_instance_shap(form_values, _model, X_scaled, _feature_columns)
    return ShapWaterfallResponse(**result)


@app.get("/predict/shap/global", response_model=list[GlobalShapEntry])
def predict_shap_global():
    """Precomputed at startup -- doesn't depend on any request, model/data don't
    change while the server is running."""
    return [GlobalShapEntry(**row) for row in _global_shap]


@app.get("/predict/risk-leaderboard", response_model=list[LeaderboardEntry])
def predict_risk_leaderboard(top_n: int = Query(default=20, ge=1, le=100)):
    """Deployed model's highest-risk-of-leaving employees among those the dataset
    marks as still on the roster."""
    board = risk_leaderboard(_model, _scaler, _encoded_df, _df, _feature_columns, top_n=top_n)
    return [
        LeaderboardEntry(
            rank=i + 1,
            department=row.Department,
            job_role=row.JobRole,
            age=int(row.Age),
            monthly_income=int(row.MonthlyIncome),
            years_at_company=int(row.YearsAtCompany),
            over_time=row.OverTime,
            attrition_probability=float(row.attrition_probability),
        )
        for i, row in enumerate(board.itertuples())
    ]
