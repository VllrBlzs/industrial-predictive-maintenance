CREATE TABLE IF NOT EXISTS prediction_history (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    machine_id TEXT NOT NULL,
    failure_probability DOUBLE PRECISION NOT NULL
        CHECK (
            failure_probability >= 0
            AND failure_probability <= 1
        ),
    risk_level TEXT NOT NULL
        CHECK (
            risk_level IN (
                'low',
                'medium',
                'high',
                'critical'
            )
        ),
    prediction SMALLINT NOT NULL
        CHECK (
            prediction IN (0, 1)
        ),
    threshold DOUBLE PRECISION NOT NULL,
    torque DOUBLE PRECISION,
    tool_wear DOUBLE PRECISION,
    rotational_speed DOUBLE PRECISION,
    model_version TEXT
);


CREATE TABLE IF NOT EXISTS alert_state (
    machine_id TEXT PRIMARY KEY,
    last_alert_time TIMESTAMPTZ,
    last_risk_level TEXT
        CHECK (
            last_risk_level IS NULL
            OR last_risk_level IN (
                'low',
                'medium',
                'high',
                'critical'
            )
        ),
    last_probability DOUBLE PRECISION
        CHECK (
            last_probability IS NULL
            OR (
                last_probability >= 0
                AND last_probability <= 1
            )
        )
);


CREATE INDEX IF NOT EXISTS
idx_prediction_history_machine_timestamp
ON prediction_history (
    machine_id,
    timestamp DESC
);
