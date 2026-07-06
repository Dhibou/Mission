"""Phase 4 (BI): aggregations and chart functions."""

import pandas as pd


def attrition_by_department(df):
    return df.groupby("Department")["Attrition"].value_counts(normalize=True).unstack()


def attrition_by_age_group(df, bins=None):
    if bins is None:
        bins = [18, 25, 35, 45, 55, 65]
    df = df.copy()
    df["AgeGroup"] = pd.cut(df["Age"], bins=bins)
    return df.groupby("AgeGroup")["Attrition"].value_counts(normalize=True).unstack()


def attrition_by_income_bracket(df, bins=None):
    if bins is None:
        bins = [0, 3000, 6000, 10000, 15000, 20000]
    df = df.copy()
    df["IncomeBracket"] = pd.cut(df["MonthlyIncome"], bins=bins)
    return df.groupby("IncomeBracket", observed=True)["Attrition"].value_counts(normalize=True).unstack()


def attrition_by_overtime(df):
    return df.groupby("OverTime")["Attrition"].value_counts(normalize=True).unstack()


def attrition_by_job_satisfaction(df):
    return df.groupby("JobSatisfaction")["Attrition"].value_counts(normalize=True).unstack()


def attrition_by_distance(df, bins=None):
    if bins is None:
        bins = [0, 5, 10, 20, 30]
    df = df.copy()
    df["DistanceBracket"] = pd.cut(df["DistanceFromHome"], bins=bins)
    return df.groupby("DistanceBracket", observed=True)["Attrition"].value_counts(normalize=True).unstack()


def numeric_correlation_matrix(df):
    numeric_df = df.select_dtypes(include="number")
    return numeric_df.corr()
