from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.model_selection import (
    train_test_split
)


PROJECT_ROOT = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)


FEATURES = [
    "Type",
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]


def test_retrained_model_matches_original():

    data_path = (
        PROJECT_ROOT
        / "data"
        / "ai4i2020.csv"
    )

    old_model_path = (
        PROJECT_ROOT
        / "models"
        / "random_forest_model.joblib"
    )

    new_model_path = (
        PROJECT_ROOT
        / "models"
        / "random_forest_model_retrained.joblib"
    )

    df = pd.read_csv(
        data_path
    )

    X = df[FEATURES]

    y = df[
        "Machine failure"
    ]

    _, X_test, _, _ = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            stratify=y,
            random_state=42,
        )
    )

    old_model = joblib.load(
        old_model_path
    )

    new_model = joblib.load(
        new_model_path
    )

    old_probability = (
        old_model
        .predict_proba(X_test)[:, 1]
    )

    new_probability = (
        new_model
        .predict_proba(X_test)[:, 1]
    )

    assert np.allclose(
        old_probability,
        new_probability
    )