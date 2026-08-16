from fastapi import (
    Depends,
    FastAPI,
    Path,
    Query,
)

from src.auth import require_api_key

from src.config import (
    MODEL_NAME,
    MODEL_VERSION,
    THRESHOLD,
)

from src.db import (
    get_alert_state,
    get_all_alert_states,
    get_prediction_history,
    insert_prediction,
    upsert_alert_state,
)

from src.predict import (
    load_model,
    predict_failure,
)

from src.schemas import (
    AlertStateResponse,
    AlertStateUpdate,
    MachineData,
    PredictionLogInput,
    PredictionResponse,
)



app = FastAPI(
    title="Industrial Predictive Maintenance API",
    version=MODEL_VERSION,
)


model = load_model()


@app.get("/")
def root():
    return {
        "message":
            "Predictive Maintenance API is running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


@app.get("/model-info")
def model_info():
    return {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "threshold": THRESHOLD,
        "model_type": "Random Forest",
        "dataset":
            "AI4I 2020 Predictive Maintenance",
    }


@app.post(
    "/predict",
    response_model=PredictionResponse,
)
def predict(
    data: MachineData,
    _: str = Depends(
        require_api_key
    ),
):
    machine_data = {
        "Type": data.Type,
        "Air temperature [K]":
            data.air_temperature,
        "Process temperature [K]":
            data.process_temperature,
        "Rotational speed [rpm]":
            data.rotational_speed,
        "Torque [Nm]":
            data.torque,
        "Tool wear [min]":
            data.tool_wear,
    }

    result = predict_failure(
        model,
        machine_data,
    )

    result[
        "model_version"
    ] = MODEL_VERSION

    return result


@app.post(
    "/prediction-history",
    status_code=201,
)
def log_prediction(
    data: PredictionLogInput,
    _: str = Depends(
        require_api_key
    ),
):
    insert_prediction(
        data
    )

    return {
        "status": "logged",
        "machine_id":
            data.machine_id,
    }

@app.get(
    "/alert-state/{machine_id}",
    response_model=AlertStateResponse,
)
def read_alert_state(
    machine_id: str = Path(
        min_length=1,
        max_length=100,
    ),
    _: str = Depends(
        require_api_key
    ),
):
    state = get_alert_state(
        machine_id
    )

    if state is None:
        return {
            "exists": False,
            "machine_id": machine_id,
            "last_alert_time": None,
            "last_risk_level": None,
            "last_probability": None,
        }

    return {
        "exists": True,
        **state,
    }


@app.put(
    "/alert-state/{machine_id}",
)
def write_alert_state(
    data: AlertStateUpdate,
    machine_id: str = Path(
        min_length=1,
        max_length=100,
    ),
    _: str = Depends(
        require_api_key
    ),
):
    timestamp = upsert_alert_state(
        machine_id=machine_id,
        risk_level=data.risk_level,
        probability=data.probability,
    )

    return {
        "status": "updated",
        "machine_id": machine_id,
        "last_alert_time": timestamp,
    }

@app.get(
    "/prediction-history",
)
def read_prediction_history(
    limit: int = Query(
        default=500,
        ge=1,
        le=5000,
    ),
    _: str = Depends(
        require_api_key
    ),
):
    return get_prediction_history(
        limit=limit
    )


@app.get(
    "/alert-states",
)
def read_alert_states(
    _: str = Depends(
        require_api_key
    ),
):
    return get_all_alert_states()