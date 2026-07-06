"""Phase 3: data cleaning and encoding functions."""

import pandas as pd


CONSTANT_COLUMNS = ["EmployeeCount", "Over18", "StandardHours"]
ID_COLUMNS = ["EmployeeNumber"]


def load_raw_data(path):
    return pd.read_csv(path)


def clean_data(df):
    df = df.drop_duplicates()
    df = df.dropna()
    df = df.drop(columns=CONSTANT_COLUMNS + ID_COLUMNS)
    return df


def encode_target(df, target_column="Attrition"):
    df = df.copy()
    df[target_column] = df[target_column].map({"Yes": 1, "No": 0})
    return df


def encode_features(df, categorical_columns):
    return pd.get_dummies(df, columns=categorical_columns, drop_first=True)


if __name__ == "__main__":
    raw = load_raw_data("data/raw/dataset.csv")

    # BI-ready: cleaned, readable columns kept intact (Department, JobRole,
    # Attrition as Yes/No, ...) for grouping/charting.
    cleaned = clean_data(raw)
    cleaned.to_csv("data/processed/cleaned.csv", index=False)

    # Model-ready: target mapped to 0/1, categoricals one-hot encoded.
    encoded = encode_target(cleaned)
    categorical_columns = encoded.select_dtypes(exclude="number").columns.tolist()
    encoded = encode_features(encoded, categorical_columns)
    encoded.to_csv("data/processed/encoded.csv", index=False)
