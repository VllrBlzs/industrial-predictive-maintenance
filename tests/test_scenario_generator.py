import pandas as pd

from benchmarks.generate_scenarios import (
    SCENARIO_TYPES,
    generate_scenarios,
    validate_scenarios,
)


RUNS_PER_SYNTHETIC_SCENARIO = 20
STEPS_PER_RUN = 20


def _default_scenarios():
    return generate_scenarios(
        runs_per_synthetic_scenario=RUNS_PER_SYNTHETIC_SCENARIO,
        steps_per_run=STEPS_PER_RUN,
        seed=42,
    )


def test_default_benchmark_has_expected_event_counts():
    data = _default_scenarios()
    counts = data.groupby("scenario_type").size().to_dict()

    assert len(data) == 2800
    assert set(data["scenario_type"]) == set(SCENARIO_TYPES)
    assert counts == {
        "mixed_failure_holdout": 2000,
        "sensor_noise": 400,
        "slow_process_drift": 400,
    }


def test_generation_is_deterministic():
    first = _default_scenarios()
    second = _default_scenarios()

    pd.testing.assert_frame_equal(first, second)


def test_mixed_holdout_matches_original_failure_split():
    data = _default_scenarios()
    mixed = data[data["scenario_type"] == "mixed_failure_holdout"]

    assert mixed["actual_failure"].sum() == 68
    assert mixed.loc[
        mixed["actual_failure"] == 1,
        "failure_mode",
    ].nunique() >= 4
    assert mixed["source"].eq("ai4i_holdout").all()
    assert mixed["timestep"].eq(0).all()


def test_slow_drift_crosses_failure_boundary():
    data = _default_scenarios()
    slow = data[data["scenario_type"] == "slow_process_drift"]

    assert slow.groupby("scenario_id")["actual_failure"].sum().gt(0).all()
    assert slow["failure_onset_step"].between(1, STEPS_PER_RUN - 1).all()


def test_sensor_noise_creates_false_threshold_alerts_only():
    data = _default_scenarios()
    noise = data[data["scenario_type"] == "sensor_noise"]

    assert noise["actual_failure"].sum() == 0
    assert (
        noise["sensor_noise_active"].sum()
        == 3 * RUNS_PER_SYNTHETIC_SCENARIO
    )
    assert noise["engineering_threshold_alert"].sum() == 60
    assert noise["failure_onset_step"].eq(-1).all()


def test_generated_data_passes_validation():
    data = _default_scenarios()

    validate_scenarios(
        data,
        runs_per_synthetic_scenario=RUNS_PER_SYNTHETIC_SCENARIO,
        steps_per_run=STEPS_PER_RUN,
    )
