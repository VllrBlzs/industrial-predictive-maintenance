import os

import psycopg

from src.schemas import PredictionLogInput


def get_connection():
    return psycopg.connect(
        host=os.getenv(
            "POSTGRES_HOST",
            "db",
        ),
        port=int(
            os.getenv(
                "POSTGRES_PORT",
                "5432",
            )
        ),
        dbname=os.getenv(
            "POSTGRES_DB",
        ),
        user=os.getenv(
            "POSTGRES_USER",
        ),
        password=os.getenv(
            "POSTGRES_PASSWORD",
        ),
    )


def insert_prediction(
    data: PredictionLogInput,
):
    with get_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO prediction_history (
                    machine_id,
                    failure_probability,
                    risk_level,
                    prediction,
                    threshold,
                    torque,
                    tool_wear,
                    rotational_speed,
                    model_version
                )
                VALUES (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
                """,
                (
                    data.machine_id,
                    data.failure_probability,
                    data.risk_level,
                    data.prediction,
                    data.threshold,
                    data.torque,
                    data.tool_wear,
                    data.rotational_speed,
                    data.model_version,
                ),
            )


def get_alert_state(machine_id: str):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    machine_id,
                    last_alert_time,
                    last_risk_level,
                    last_probability
                FROM alert_state
                WHERE machine_id = %s
                """,
                (machine_id,),
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return {
                "machine_id": row[0],
                "last_alert_time": row[1],
                "last_risk_level": row[2],
                "last_probability": row[3],
            }


def upsert_alert_state(
    machine_id: str,
    risk_level: str,
    probability: float,
):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO alert_state (
                    machine_id,
                    last_alert_time,
                    last_risk_level,
                    last_probability
                )
                VALUES (
                    %s,
                    NOW(),
                    %s,
                    %s
                )

                ON CONFLICT (machine_id)
                DO UPDATE SET
                    last_alert_time = NOW(),
                    last_risk_level = EXCLUDED.last_risk_level,
                    last_probability = EXCLUDED.last_probability

                RETURNING last_alert_time
                """,
                (
                    machine_id,
                    risk_level,
                    probability,
                ),
            )

            row = cursor.fetchone()

            return row[0]

def get_prediction_history(
    limit: int = 500,
):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    timestamp,
                    machine_id,
                    failure_probability,
                    risk_level,
                    prediction,
                    threshold,
                    torque,
                    tool_wear,
                    rotational_speed,
                    model_version
                FROM prediction_history
                ORDER BY timestamp DESC
                LIMIT %s
                """,
                (limit,),
            )

            rows = cursor.fetchall()

            return [
                {
                    "timestamp": row[0],
                    "machine_id": row[1],
                    "failure_probability": row[2],
                    "risk_level": row[3],
                    "prediction": row[4],
                    "threshold": row[5],
                    "torque": row[6],
                    "tool_wear": row[7],
                    "rotational_speed": row[8],
                    "model_version": row[9],
                }
                for row in rows
            ]


def get_all_alert_states():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    machine_id,
                    last_alert_time,
                    last_risk_level,
                    last_probability
                FROM alert_state
                ORDER BY last_alert_time DESC NULLS LAST
                """
            )

            rows = cursor.fetchall()

            return [
                {
                    "machine_id": row[0],
                    "last_alert_time": row[1],
                    "last_risk_level": row[2],
                    "last_probability": row[3],
                }
                for row in rows
            ]