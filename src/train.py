import json
from pathlib import Path

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import (
    MODEL_VERSION,
    THRESHOLD,
)


# --------------------------------------------------
# PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "ai4i2020.csv"
)

MODEL_OUTPUT_PATH = (
    PROJECT_ROOT
    / "models"
    / "random_forest_model_retrained.joblib"
)

REPORT_OUTPUT_PATH = (
    PROJECT_ROOT
    / "models"
    / "training_report.json"
)


# --------------------------------------------------
# FEATURES
# --------------------------------------------------

CATEGORICAL_FEATURES = [
    "Type"
]

NUMERIC_FEATURES = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]

FEATURES = (
    CATEGORICAL_FEATURES
    + NUMERIC_FEATURES
)

TARGET = "Machine failure"


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

def load_data():

    df = pd.read_csv(
        DATA_PATH
    )

    X = df[
        FEATURES
    ].copy()

    y = df[
        TARGET
    ].copy()

    return X, y


# --------------------------------------------------
# BUILD MODEL PIPELINE
# --------------------------------------------------

def build_model():

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "categorical",
                OneHotEncoder(
                    handle_unknown="ignore"
                ),
                CATEGORICAL_FEATURES,
            ),
            (
                "numeric",
                StandardScaler(),
                NUMERIC_FEATURES,
            ),
        ]
    )

    classifier = RandomForestClassifier(
        n_estimators=200,
        max_depth=None,
        min_samples_split=10,
        min_samples_leaf=5,
        max_features=None,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    )

    model = Pipeline(
        steps=[
            (
                "preprocessor",
                preprocessor
            ),
            (
                "classifier",
                classifier
            ),
        ]
    )

    return model


# --------------------------------------------------
# EVALUATION
# --------------------------------------------------

def evaluate_model(
    model,
    X_test,
    y_test,
):

    failure_probability = (
        model
        .predict_proba(X_test)[:, 1]
    )

    prediction = (
        failure_probability
        >= THRESHOLD
    ).astype(int)

    precision = precision_score(
        y_test,
        prediction,
        zero_division=0
    )

    recall = recall_score(
        y_test,
        prediction,
        zero_division=0
    )

    f1 = f1_score(
        y_test,
        prediction,
        zero_division=0
    )

    average_precision = (
        average_precision_score(
            y_test,
            failure_probability
        )
    )

    tn, fp, fn, tp = (
        confusion_matrix(
            y_test,
            prediction
        ).ravel()
    )

    metrics = {
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "average_precision": float(
            average_precision
        ),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
    }

    return metrics


# --------------------------------------------------
# TRAIN
# --------------------------------------------------

def main():

    print(
        "Loading dataset..."
    )

    X, y = load_data()

    print(
        f"Dataset size: {len(X)}"
    )

    print(
        f"Failures: {int(y.sum())}"
    )


    # ----------------------------------------------
    # TRAIN / TEST SPLIT
    # ----------------------------------------------

    X_train, X_test, y_train, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            stratify=y,
            random_state=42,
        )
    )

    print(
        f"Train samples: {len(X_train)}"
    )

    print(
        f"Test samples: {len(X_test)}"
    )


    # ----------------------------------------------
    # MODEL
    # ----------------------------------------------

    model = build_model()

    print(
        "Training Random Forest..."
    )

    model.fit(
        X_train,
        y_train
    )


    # ----------------------------------------------
    # EVALUATION
    # ----------------------------------------------

    metrics = evaluate_model(
        model,
        X_test,
        y_test,
    )


    print()
    print(
        "Evaluation at threshold:",
        THRESHOLD
    )

    print(
        f"Precision: "
        f"{metrics['precision']:.4f}"
    )

    print(
        f"Recall: "
        f"{metrics['recall']:.4f}"
    )

    print(
        f"F1: "
        f"{metrics['f1']:.4f}"
    )

    print(
        f"Average precision: "
        f"{metrics['average_precision']:.4f}"
    )

    print(
        f"TP: {metrics['true_positives']}"
    )

    print(
        f"FP: {metrics['false_positives']}"
    )

    print(
        f"FN: {metrics['false_negatives']}"
    )

    print(
        f"TN: {metrics['true_negatives']}"
    )


    # ----------------------------------------------
    # SAVE MODEL
    # ----------------------------------------------

    MODEL_OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(
        model,
        MODEL_OUTPUT_PATH
    )

    print()
    print(
        "Model saved to:"
    )

    print(
        MODEL_OUTPUT_PATH
    )


    # ----------------------------------------------
    # SAVE TRAINING REPORT
    # ----------------------------------------------

    report = {
        "model_version": MODEL_VERSION,
        "model_type": (
            "RandomForestClassifier"
        ),
        "threshold": THRESHOLD,
        "dataset": (
            "AI4I 2020 Predictive Maintenance"
        ),
        "dataset_rows": int(
            len(X)
        ),
        "train_samples": int(
            len(X_train)
        ),
        "test_samples": int(
            len(X_test)
        ),
        "features": FEATURES,
        "random_state": 42,
        "model_parameters": {
            "n_estimators": 200,
            "max_depth": None,
            "min_samples_split": 10,
            "min_samples_leaf": 5,
            "max_features": None,
            "class_weight": (
                "balanced_subsample"
            ),
        },
        "metrics": metrics,
    }


    with open(
        REPORT_OUTPUT_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )


    print(
        "Training report saved to:"
    )

    print(
        REPORT_OUTPUT_PATH
    )


if __name__ == "__main__":
    main()