import joblib
import pandas as pd
from pathlib import Path

from src.config import (
    THRESHOLD,
    LOW_RISK_MAX,
    HIGH_RISK_MIN,
    CRITICAL_RISK_MIN,
)


MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "models"
    / "random_forest_model.joblib"
)


def load_model():
    return joblib.load(MODEL_PATH)


def predict_failure(model, machine_data):
    input_df = pd.DataFrame(
        [machine_data]
    )

    failure_probability = (
        model.predict_proba(
            input_df
        )[0, 1]
    )

    prediction = int(
        failure_probability
        >= THRESHOLD
    )

    if failure_probability < LOW_RISK_MAX:
        risk_level = "low"

    elif failure_probability < HIGH_RISK_MIN:
        risk_level = "medium"

    elif failure_probability < CRITICAL_RISK_MIN:
        risk_level = "high"

    else:
        risk_level = "critical"

    return {
        "failure_probability": round(
            float(failure_probability),
            4
        ),
        "prediction": prediction,
        "risk_level": risk_level,
        "threshold": THRESHOLD,
    }


if __name__ == "__main__":
    model = load_model()

    example_machine = {
        "Type": "M",
        "Air temperature [K]": 300.0,
        "Process temperature [K]": 310.0,
        "Rotational speed [rpm]": 1450,
        "Torque [Nm]": 50.0,
        "Tool wear [min]": 180,
    }

    result = predict_failure(
        model,
        example_machine
    )

    print(result)