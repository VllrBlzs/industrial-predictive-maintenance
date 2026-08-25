import json
import os
import urllib.request

import pandas as pd
import streamlit as st


API_BASE_URL = os.getenv(
    "INTERNAL_API_URL",
    "http://api:8000",
)

API_KEY = os.getenv(
    "API_KEY",
    "",
)


st.set_page_config(
    page_title="Predictive Maintenance Dashboard",
    layout="wide",
)

st.title(
    "Industrial Predictive Maintenance"
)


def format_utc_timestamp(value):
    timestamp = pd.to_datetime(
        value,
        errors="coerce",
        utc=True,
    )

    if pd.isna(timestamp):
        return "-"

    return timestamp.strftime(
        "%Y-%m-%d %H:%M"
    )


def api_get(path):
    request = urllib.request.Request(
        f"{API_BASE_URL}{path}",
        headers={
            "X-API-Key": API_KEY
        },
    )

    with urllib.request.urlopen(
        request,
        timeout=10,
    ) as response:
        return json.load(response)


@st.fragment(
    run_every="10s"
)
def render_dashboard():

    try:
        history = api_get(
            "/prediction-history?limit=1000"
        )

        alert_states = api_get(
            "/alert-states"
        )

    except Exception as exc:
        st.error(
            f"Data API unavailable: {exc}"
        )
        return

    if not history:
        st.info(
            "No prediction history available."
        )
        return

    df = pd.DataFrame(
        history
    )

    df[
        "timestamp"
    ] = pd.to_datetime(
        df["timestamp"],
        errors="coerce",
        utc=True,
    )

    df = df.sort_values(
        "timestamp"
    )

    machine_ids = sorted(
        df[
            "machine_id"
        ].dropna().unique()
    )

    if not machine_ids:
        st.info(
            "No machine data available."
        )
        return

    selected_machine = st.selectbox(
        "Machine",
        machine_ids,
    )

    machine_df = df[
        df["machine_id"]
        == selected_machine
    ].copy()

    machine_df = machine_df.sort_values(
        "timestamp"
    )

    latest = machine_df.iloc[
        -1
    ]

    alert_df = pd.DataFrame(
        alert_states
    )

    machine_alert = None

    if not alert_df.empty:
        matching_alerts = alert_df[
            alert_df["machine_id"]
            == selected_machine
        ]

        if not matching_alerts.empty:
            machine_alert = (
                matching_alerts.iloc[0]
            )

    col1, col2, col3, col4 = (
        st.columns(4)
    )

    col1.metric(
        "Machine",
        selected_machine,
    )

    col2.metric(
        "Current risk",
        str(
            latest["risk_level"]
        ).upper(),
    )

    col3.metric(
        "Failure probability",
        f"{latest['failure_probability'] * 100:.1f}%",
    )

    col4.metric(
        "Prediction",
        int(
            latest["prediction"]
        ),
    )

    st.subheader(
        "Alert state"
    )

    if machine_alert is None:

        st.write(
            "No alert has been recorded "
            "for this machine."
        )

    else:

        alert_col1, alert_col2, alert_col3 = (
            st.columns(3)
        )

        alert_col1.metric(
            "Last alert risk",
            str(
                machine_alert[
                    "last_risk_level"
                ]
            ).upper(),
        )

        probability = machine_alert[
            "last_probability"
        ]

        if probability is not None:
            probability_text = (
                f"{probability * 100:.1f}%"
            )
        else:
            probability_text = "-"

        alert_col2.metric(
            "Last alert probability",
            probability_text,
        )

        last_alert_time = machine_alert[
            "last_alert_time"
        ]

        alert_col3.metric(
            "Last alert (UTC)",
            format_utc_timestamp(
                last_alert_time
            ),
        )

    st.subheader(
        "Failure probability history"
    )

    chart_df = machine_df[
        [
            "timestamp",
            "failure_probability",
        ]
    ].set_index(
        "timestamp"
    )

    st.line_chart(
        chart_df
    )

    st.subheader(
        "Risk distribution"
    )

    risk_distribution = (
        machine_df[
            "risk_level"
        ]
        .value_counts()
        .reindex(
            [
                "low",
                "medium",
                "high",
                "critical",
            ],
            fill_value=0,
        )
    )

    st.bar_chart(
        risk_distribution,
        x_label="Risk level",
        y_label="Records",
        sort=False,
    )

    st.subheader(
        "Prediction history"
    )

    display_columns = [
        "timestamp",
        "machine_id",
        "failure_probability",
        "risk_level",
        "prediction",
        "threshold",
        "torque",
        "tool_wear",
        "rotational_speed",
        "model_version",
    ]

    display_df = machine_df[
        display_columns
    ].sort_values(
        "timestamp",
        ascending=False,
    ).copy()

    display_df[
        "timestamp"
    ] = display_df[
        "timestamp"
    ].map(
        format_utc_timestamp
    )

    display_df = display_df.rename(
        columns={
            "timestamp": "timestamp_utc"
        }
    )

    st.dataframe(
        display_df,
        width="stretch",
    )


render_dashboard()
