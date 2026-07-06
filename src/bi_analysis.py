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
