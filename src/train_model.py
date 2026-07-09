"""Phase 4 (IA): trains two candidate models and keeps the one that wins on recall."""

import json
import pickle

import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

MODEL_BUILDERS = {
    "random_forest": lambda: RandomForestClassifier(random_state=42, class_weight="balanced"),
    # GradientBoostingClassifier has no class_weight option (unlike RandomForest), so the
    # same class-imbalance handling is applied via sample_weight instead, for a fair comparison.
    "gradient_boosting": lambda: GradientBoostingClassifier(random_state=42),
}


def train_all(df, target_column):
    X = df.drop(columns=[target_column])
    y = df[target_column]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Tree ensembles (Random Forest, Gradient Boosting) split on per-feature thresholds,
    # so a monotonic per-column transform like StandardScaler can't change which splits
    # get picked -- accuracy/precision/recall are unaffected either way. Scaling is done
    # anyway (and the scaler exported alongside the models) because it's a required step
    # for the project's data pipeline, and it's what a distance-based or linear model
    # (kNN, SVM, logistic regression) run on this same warehouse would actually need.
    scaler = StandardScaler()
    X_train_scaled = pd.DataFrame(scaler.fit_transform(X_train), columns=X_train.columns, index=X_train.index)
    X_test_scaled = pd.DataFrame(scaler.transform(X_test), columns=X_test.columns, index=X_test.index)

    sample_weight = compute_sample_weight("balanced", y_train)

    models = {}
    for name, build in MODEL_BUILDERS.items():
        model = build()
        if name == "random_forest":
            model.fit(X_train_scaled, y_train)
        else:
            model.fit(X_train_scaled, y_train, sample_weight=sample_weight)
        models[name] = model

    return models, scaler, X_test_scaled, y_test


def evaluate(model, X_test, y_test):
    y_pred = model.predict(X_test)
    return {
        "accuracy": accuracy_score(y_test, y_pred),
        "precision": precision_score(y_test, y_pred),
        "recall": recall_score(y_test, y_pred),
        "f1": f1_score(y_test, y_pred),
        "confusion_matrix": confusion_matrix(y_test, y_pred),
        "report": classification_report(y_test, y_pred),
    }


def select_best(all_metrics):
    """Recall on the attrition ('Yes') class is the business-critical metric (see
    reports/report.md) -- ties broken by accuracy."""
    return max(all_metrics, key=lambda name: (all_metrics[name]["recall"], all_metrics[name]["accuracy"]))


def save_model(model, path):
    with open(path, "wb") as f:
        pickle.dump(model, f)


def save_metrics(all_metrics, selected, path):
    with open(path, "w") as f:
        json.dump(
            {
                "models": {
                    name: {
                        "accuracy": metrics["accuracy"],
                        "precision": metrics["precision"],
                        "recall": metrics["recall"],
                        "f1": metrics["f1"],
                        "confusion_matrix": metrics["confusion_matrix"].tolist(),
                    }
                    for name, metrics in all_metrics.items()
                },
                "selected_model": selected,
                "selection_reason": "Highest recall on the attrition ('Yes') class, the metric that matters "
                "most for this business problem -- ties broken by accuracy.",
            },
            f,
            indent=2,
        )


if __name__ == "__main__":
    df = pd.read_csv("data/processed/encoded.csv")
    models, scaler, X_test, y_test = train_all(df, target_column="Attrition")

    all_metrics = {name: evaluate(model, X_test, y_test) for name, model in models.items()}
    for name, metrics in all_metrics.items():
        print(f"--- {name} ---")
        print(f"Accuracy:  {metrics['accuracy']:.3f}")
        print(f"Precision: {metrics['precision']:.3f}")
        print(f"Recall:    {metrics['recall']:.3f}")
        print(f"F1:        {metrics['f1']:.3f}")
        print("Confusion matrix:\n", metrics["confusion_matrix"])
        print(metrics["report"])
        save_model(models[name], f"models/attrition_model_{name}.pkl")

    selected = select_best(all_metrics)
    print(f"Selected model: {selected} (highest recall, tie-break accuracy)")
    save_model(models[selected], "models/attrition_model.pkl")
    save_model(scaler, "models/scaler.pkl")
    save_metrics(all_metrics, selected, "models/metrics.json")
