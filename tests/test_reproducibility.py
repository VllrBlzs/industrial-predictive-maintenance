from pathlib import Path

import joblib
import numpy as np
from sklearn.model_selection import train_test_split

from src.train import build_model, load_data


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_training_pipeline_reproduces_reference_predictions():
    X, y = load_data()

    X_train, X_test, y_train, _ = train_test_split(
        X,
        y,
        test_size=0.20,
        stratify=y,
        random_state=42,
    )

    reference_model = joblib.load(
        PROJECT_ROOT
        / "models"
        / "random_forest_model.joblib"
    )

    retrained_model = build_model()
    retrained_model.fit(
        X_train,
        y_train,
    )

    reference_probability = (
        reference_model.predict_proba(X_test)[:, 1]
    )
    retrained_probability = (
        retrained_model.predict_proba(X_test)[:, 1]
    )

    np.testing.assert_allclose(
        reference_probability,
        retrained_probability,
        rtol=1e-12,
        atol=1e-12,
    )
