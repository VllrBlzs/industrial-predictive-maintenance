import pandas as pd
import pytest

from benchmarks.evaluate_scenarios import (
    METHOD_COLUMNS,
    PROJECT_ROOT,
    _portable_path,
    build_run_metrics,
    classification_metrics,
)


def test_classification_metrics_counts_and_rates():
    metrics = classification_metrics(
        actual=[1, 1, 0, 0],
        alert=[1, 0, 1, 0],
    )

    assert metrics["true_positives"] == 1
    assert metrics["false_positives"] == 1
    assert metrics["false_negatives"] == 1
    assert metrics["true_negatives"] == 1
    assert metrics["recall"] == pytest.approx(0.5)
    assert metrics["precision"] == pytest.approx(0.5)
    assert metrics["false_positive_rate"] == pytest.approx(0.5)


def test_classification_metrics_handles_no_positive_predictions():
    metrics = classification_metrics(
        actual=[1, 0, 0],
        alert=[0, 0, 0],
    )

    assert metrics["recall"] == 0.0
    assert metrics["precision"] == 0.0
    assert metrics["false_positive_rate"] == 0.0


def test_run_metrics_calculates_first_alert_and_lead_steps():
    data = pd.DataFrame(
        {
            "scenario_id": ["slow_process_drift-001"] * 4,
            "scenario_type": ["slow_process_drift"] * 4,
            "source": ["synthetic"] * 4,
            "timestep": [0, 1, 2, 3],
            "actual_failure": [0, 0, 1, 1],
            "engineering_threshold_alert": [0, 1, 1, 1],
            "random_forest_alert_0.40": [0, 0, 1, 1],
            "random_forest_alert_0.60": [0, 0, 0, 0],
            "random_forest_alert_0.80": [0, 0, 0, 0],
        }
    )

    metrics = build_run_metrics(data)
    engineering = metrics[
        metrics["method"] == "engineering_threshold"
    ].iloc[0]
    rf_040 = metrics[
        metrics["method"] == "random_forest_0.40"
    ].iloc[0]

    assert set(metrics["method"]) == set(METHOD_COLUMNS)
    assert engineering["first_alert_step"] == 1
    assert engineering["failure_onset_step"] == 2
    assert engineering["lead_steps"] == 1
    assert engineering["preventive_alert"] == 1
    assert engineering["consecutive_alert_pairs"] == 2
    assert rf_040["first_alert_step"] == 2
    assert rf_040["lead_steps"] == 0
    assert rf_040["preventive_alert"] == 0
    assert rf_040["detected_by_onset"] == 1


def test_metadata_paths_do_not_expose_local_directories(tmp_path):
    project_file = PROJECT_ROOT / "benchmarks" / "data" / "events.csv"
    external_file = tmp_path / "reference-model.joblib"

    assert _portable_path(project_file) == "benchmarks/data/events.csv"
    assert _portable_path(external_file) == "reference-model.joblib"
