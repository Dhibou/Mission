"""Phase 3: data cleaning and encoding functions."""

import pandas as pd


def load_raw_data(path):
    return pd.read_csv(path)


def clean_data(df):
    df = df.drop_duplicates()
    df = df.dropna()
    return df


def encode_features(df, categorical_columns):
    return pd.get_dummies(df, columns=categorical_columns, drop_first=True)


if __name__ == "__main__":
    raw = load_raw_data("data/raw/dataset.csv")
    cleaned = clean_data(raw)
    cleaned.to_csv("data/processed/cleaned.csv", index=False)
