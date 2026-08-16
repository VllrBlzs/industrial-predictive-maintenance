from typing import Literal

from pydantic import BaseModel, Field

from datetime import datetime


class MachineData(BaseModel):
    Type: Literal["L", "M", "H"]

    air_temperature: float = Field(
        gt=0,
        description="Air temperature in Kelvin",
    )

    process_temperature: float = Field(
        gt=0,
        description="Process temperature in Kelvin",
    )

    rotational_speed: float = Field(
        gt=0,
        description="Rotational speed in rpm",
    )

    torque: float = Field(
        ge=0,
        description="Torque in Nm",
    )

    tool_wear: float = Field(
        ge=0,
        description="Tool wear in minutes",
    )


class PredictionResponse(BaseModel):
    failure_probability: float
    prediction: int
    risk_level: str
    threshold: float
    model_version: str


class PredictionLogInput(BaseModel):
    machine_id: str = Field(
        min_length=1,
        max_length=100,
    )

    failure_probability: float = Field(
        ge=0,
        le=1,
    )

    risk_level: Literal[
        "low",
        "medium",
        "high",
        "critical",
    ]

    prediction: Literal[
        0,
        1,
    ]

    threshold: float = Field(
        ge=0,
        le=1,
    )

    torque: float = Field(
        ge=0,
    )

    tool_wear: float = Field(
        ge=0,
    )

    rotational_speed: float = Field(
        gt=0,
    )

    model_version: str = Field(
        min_length=1,
    )

class AlertStateUpdate(BaseModel):
    risk_level: Literal[
        "low",
        "medium",
        "high",
        "critical",
    ]

    probability: float = Field(
        ge=0,
        le=1,
    )


class AlertStateResponse(BaseModel):
    exists: bool
    machine_id: str
    last_alert_time: datetime | None
    last_risk_level: Literal[
        "low",
        "medium",
        "high",
        "critical",
    ] | None
    last_probability: float | None