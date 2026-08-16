from src.config import THRESHOLD
from src.predict import load_model, predict_failure


model = load_model()


EXAMPLE_MACHINE = {
    "Type": "M",
    "Air temperature [K]": 300.0,
    "Process temperature [K]": 310.0,
    "Rotational speed [rpm]": 1450,
    "Torque [Nm]": 50.0,
    "Tool wear [min]": 180,
}


def test_model_loads():
    assert model is not None
    assert hasattr(model, "predict_proba")


def test_prediction_structure():
    result = predict_failure(
        model,
        EXAMPLE_MACHINE
    )

    assert "failure_probability" in result
    assert "prediction" in result
    assert "risk_level" in result
    assert "threshold" in result

    assert 0 <= result["failure_probability"] <= 1
    assert result["prediction"] in [0, 1]

    assert result["risk_level"] in [
        "low",
        "medium",
        "high",
        "critical",
    ]

    assert result["threshold"] == THRESHOLD


def test_prediction_matches_threshold():
    result = predict_failure(
        model,
        EXAMPLE_MACHINE
    )

    expected_prediction = int(
        result["failure_probability"]
        >= THRESHOLD
    )

    assert (
        result["prediction"]
        == expected_prediction
    )


def test_risk_level_matches_probability():
    result = predict_failure(
        model,
        EXAMPLE_MACHINE
    )

    probability = result[
        "failure_probability"
    ]

    if probability < 0.30:
        expected_risk = "low"

    elif probability < 0.60:
        expected_risk = "medium"

    elif probability < 0.80:
        expected_risk = "high"

    else:
        expected_risk = "critical"

    assert (
        result["risk_level"]
        == expected_risk
    )


def test_prediction_is_deterministic():
    first_result = predict_failure(
        model,
        EXAMPLE_MACHINE
    )

    second_result = predict_failure(
        model,
        EXAMPLE_MACHINE
    )

    assert first_result == second_result


def test_prediction_has_expected_keys():
    result = predict_failure(
        model,
        EXAMPLE_MACHINE
    )

    assert set(result.keys()) == {
        "failure_probability",
        "prediction",
        "risk_level",
        "threshold",
    }