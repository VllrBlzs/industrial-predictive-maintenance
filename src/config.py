import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)

ENV_PATH = (
    PROJECT_ROOT
    / ".env"
)

load_dotenv(
    ENV_PATH
)


MODEL_VERSION = "1.0.0"

MODEL_NAME = (
    "Random Forest - AI4I Predictive Maintenance"
)

MODEL_FILE = "random_forest_model.joblib"

THRESHOLD = 0.60

LOW_RISK_MAX = 0.30
HIGH_RISK_MIN = THRESHOLD
CRITICAL_RISK_MIN = 0.80


API_KEY = os.getenv(
    "API_KEY"
)