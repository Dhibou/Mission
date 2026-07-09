

import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

DIMENSION_COLUMNS = ["Department", "JobRole", "EducationField", "MaritalStatus", "Gender", "BusinessTravel"]

MEASURE_COLUMNS = [
    "Age", "DailyRate", "DistanceFromHome", "Education", "EnvironmentSatisfaction",
    "HourlyRate", "JobInvolvement", "JobLevel", "JobSatisfaction", "MonthlyIncome",
    "MonthlyRate", "NumCompaniesWorked", "PercentSalaryHike", "PerformanceRating",
    "RelationshipSatisfaction", "StockOptionLevel", "TotalWorkingYears",
    "TrainingTimesLastYear", "WorkLifeBalance", "YearsAtCompany", "YearsInCurrentRole",
    "YearsSinceLastPromotion", "YearsWithCurrManager",
]


def get_engine():
    host = os.environ.get("DB_HOST", "localhost")
    port = os.environ.get("DB_PORT", "5432")
    name = os.environ.get("DB_NAME", "attrition_dw")
    user = os.environ.get("DB_USER", "postgres")
    password = os.environ.get("DB_PASSWORD", "postgres")
    return create_engine(f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}")


def extract(cleaned_csv_path):
    """Pull the source data (Phase 3's cleaned, BI-ready CSV) and assign the
    surrogate key every downstream table (staging, fact) will share."""
    staging = pd.read_csv(cleaned_csv_path)
    staging.insert(0, "EmployeeKey", range(1, len(staging) + 1))
    return staging


def _build_dimension(staging, column):
    """Distinct values of one categorical column, each given a surrogate key."""
    key_col = f"{column}Key"
    dim = pd.DataFrame({column: sorted(staging[column].unique())})
    dim.insert(0, key_col, range(1, len(dim) + 1))
    return dim


def _build_fact(staging, dimensions):
    """Fact table: one row per employee, FKs to each dimension + all measures."""
    fact = staging.copy()

    for column, dim in dimensions.items():
        key_col = f"{column}Key"
        fact = fact.merge(dim, on=column, how="left")
        fact = fact.drop(columns=[column])

    fact["AttritionFlag"] = (fact["Attrition"] == "Yes").astype(int)

    fact_columns = (
        ["EmployeeKey"]
        + [f"{c}Key" for c in dimensions]
        + ["OverTime", "Attrition", "AttritionFlag"]
        + MEASURE_COLUMNS
    )
    return fact[fact_columns]


def transform(staging):
    """Staging -> star schema: a dimension table per categorical attribute, plus
    the fact table those dimensions were carved out of."""
    dimensions = {column: _build_dimension(staging, column) for column in DIMENSION_COLUMNS}
    fact = _build_fact(staging, dimensions)
    return dimensions, fact


def load(staging, dimensions, fact, engine, csv_dir):
    """Write the staging table + full star schema into the warehouse (PostgreSQL + CSV)."""
    Path(csv_dir).mkdir(parents=True, exist_ok=True)

    # if_exists="replace" -- this is a rebuildable warehouse, not a system of record.
    staging.to_sql("StagingEmployee", engine, index=False, if_exists="replace")
    staging.to_csv(Path(csv_dir) / "StagingEmployee.csv", index=False)

    for column, dim in dimensions.items():
        table_name = f"Dim{column}"
        dim.to_sql(table_name, engine, index=False, if_exists="replace")
        dim.to_csv(Path(csv_dir) / f"{table_name}.csv", index=False)

    fact.to_sql("FactAttrition", engine, index=False, if_exists="replace")
    fact.to_csv(Path(csv_dir) / "FactAttrition.csv", index=False)


if __name__ == "__main__":
    ROOT = Path(__file__).resolve().parent.parent

    staging = extract(cleaned_csv_path=ROOT / "data" / "processed" / "cleaned.csv")
    dimensions, fact = transform(staging)
    load(
        staging, dimensions, fact,
        engine=get_engine(),
        csv_dir=ROOT / "data" / "warehouse" / "csv",
    )

    print(f"StagingEmployee: {len(staging)} rows, {len(staging.columns)} columns")
    print(f"FactAttrition: {len(fact)} rows, {len(fact.columns)} columns")
    for column, dim in dimensions.items():
        print(f"Dim{column}: {len(dim)} rows")
