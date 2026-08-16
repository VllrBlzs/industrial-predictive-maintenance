from fastapi.testclient import TestClient

from src.api import app
from src.config import (
    API_KEY,
    MODEL_VERSION,
    THRESHOLD,
)
from src.predict import (
    load_model,
    predict_failure,
)


client = TestClient(app)


VALID_MACHINE = {
    "Type": "M",
    "air_temperature": 300.0,
    "process_temperature": 310.0,
    "rotational_speed": 1450,
    "torque": 50.0,
    "tool_wear": 180,
}


AUTH_HEADERS = {
    "X-API-Key": API_KEY
}


def test_health():
    response = client.get(
        "/health"
    )

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy"
    }


def test_model_info():
    response = client.get(
        "/model-info"
    )

    assert response.status_code == 200

    data = response.json()

    assert data[
        "model_version"
    ] == MODEL_VERSION

    assert data[
        "threshold"
    ] == THRESHOLD

    assert data[
        "model_type"
    ] == "Random Forest"


def test_valid_prediction():
    response = client.post(
        "/predict",
        json=VALID_MACHINE,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200

    data = response.json()

    assert 0 <= (
        data["failure_probability"]
    ) <= 1

    assert data["prediction"] in [
        0,
        1
    ]

    assert data["risk_level"] in [
        "low",
        "medium",
        "high",
        "critical",
    ]

    assert data[
        "threshold"
    ] == THRESHOLD

    assert data[
        "model_version"
    ] == MODEL_VERSION


def test_invalid_machine_type():
    invalid_machine = (
        VALID_MACHINE.copy()
    )

    invalid_machine[
        "Type"
    ] = "X"

    response = client.post(
        "/predict",
        json=invalid_machine,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422


def test_negative_rotational_speed():
    invalid_machine = (
        VALID_MACHINE.copy()
    )

    invalid_machine[
        "rotational_speed"
    ] = -1000

    response = client.post(
        "/predict",
        json=invalid_machine,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422


def test_missing_torque():
    invalid_machine = (
        VALID_MACHINE.copy()
    )

    del invalid_machine[
        "torque"
    ]

    response = client.post(
        "/predict",
        json=invalid_machine,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422


def test_api_matches_prediction_function():
    response = client.post(
        "/predict",
        json=VALID_MACHINE,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200

    api_result = response.json()

    model = load_model()

    machine_data = {
        "Type": VALID_MACHINE["Type"],
        "Air temperature [K]":
            VALID_MACHINE["air_temperature"],
        "Process temperature [K]":
            VALID_MACHINE["process_temperature"],
        "Rotational speed [rpm]":
            VALID_MACHINE["rotational_speed"],
        "Torque [Nm]":
            VALID_MACHINE["torque"],
        "Tool wear [min]":
            VALID_MACHINE["tool_wear"],
    }

    direct_result = predict_failure(
        model,
        machine_data
    )

    assert (
        api_result[
            "failure_probability"
        ]
        == direct_result[
            "failure_probability"
        ]
    )

    assert (
        api_result[
            "prediction"
        ]
        == direct_result[
            "prediction"
        ]
    )

    assert (
        api_result[
            "risk_level"
        ]
        == direct_result[
            "risk_level"
        ]
    )


def test_zero_rotational_speed_rejected():
    invalid_machine = (
        VALID_MACHINE.copy()
    )

    invalid_machine[
        "rotational_speed"
    ] = 0

    response = client.post(
        "/predict",
        json=invalid_machine,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422


def test_negative_torque_rejected():
    invalid_machine = (
        VALID_MACHINE.copy()
    )

    invalid_machine[
        "torque"
    ] = -1

    response = client.post(
        "/predict",
        json=invalid_machine,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422


def test_zero_torque_allowed():
    machine = (
        VALID_MACHINE.copy()
    )

    machine[
        "torque"
    ] = 0

    response = client.post(
        "/predict",
        json=machine,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200


def test_zero_tool_wear_allowed():
    machine = (
        VALID_MACHINE.copy()
    )

    machine[
        "tool_wear"
    ] = 0

    response = client.post(
        "/predict",
        json=machine,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200


def test_zero_air_temperature_rejected():
    invalid_machine = (
        VALID_MACHINE.copy()
    )

    invalid_machine[
        "air_temperature"
    ] = 0

    response = client.post(
        "/predict",
        json=invalid_machine,
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422


def test_prediction_requires_api_key():
    response = client.post(
        "/predict",
        json=VALID_MACHINE,
    )

    assert response.status_code == 401


def test_prediction_rejects_wrong_api_key():
    response = client.post(
        "/predict",
        json=VALID_MACHINE,
        headers={
            "X-API-Key":
                "this-is-the-wrong-key"
        },
    )

    assert response.status_code == 401