"""Evaluate the engineering rule and existing Random Forest on the benchmark."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import joblib
import numpy as np
import pandas as pd
import sklearn

try:
    from benchmarks.generate_scenarios import MODEL_FEATURES
except ModuleNotFoundError:
    from generate_scenarios import MODEL_FEATURES


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EVENTS_PATH = (
    PROJECT_ROOT / "benchmarks" / "data" / "scenario_events.csv"
)
DEFAULT_MODEL_PATH = (
    PROJECT_ROOT / "models" / "random_forest_model.joblib"
)
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "benchmarks" / "results"

ML_THRESHOLDS = (0.40, 0.60, 0.80)
PROBABILITY_DECIMALS = 12
METHOD_COLUMNS = {
    "engineering_threshold": "engineering_threshold_alert",
    "random_forest_0.40": "random_forest_alert_0.40",
    "random_forest_0.60": "random_forest_alert_0.60",
    "random_forest_0.80": "random_forest_alert_0.80",
}


def _safe_rate(numerator: int, denominator: int) -> float:
    return float(numerator / denominator) if denominator else 0.0


def classification_metrics(
    actual: Iterable[int],
    alert: Iterable[int],
) -> dict[str, float | int]:
    actual_array = np.asarray(list(actual), dtype=int)
    alert_array = np.asarray(list(alert), dtype=int)
    if len(actual_array) != len(alert_array):
        raise ValueError("actual and alert must have equal length")
    if not set(np.unique(actual_array)).issubset({0, 1}):
        raise ValueError("actual must be binary")
    if not set(np.unique(alert_array)).issubset({0, 1}):
        raise ValueError("alert must be binary")

    true_positives = int(
        ((actual_array == 1) & (alert_array == 1)).sum()
    )
    false_positives = int(
        ((actual_array == 0) & (alert_array == 1)).sum()
    )
    false_negatives = int(
        ((actual_array == 1) & (alert_array == 0)).sum()
    )
    true_negatives = int(
        ((actual_array == 0) & (alert_array == 0)).sum()
    )

    return {
        "events": int(len(actual_array)),
        "failures": int(actual_array.sum()),
        "alerts": int(alert_array.sum()),
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "true_negatives": true_negatives,
        "recall": _safe_rate(
            true_positives,
            true_positives + false_negatives,
        ),
        "precision": _safe_rate(
            true_positives,
            true_positives + false_positives,
        ),
        "false_positive_rate": _safe_rate(
            false_positives,
            false_positives + true_negatives,
        ),
    }


def add_model_predictions(
    events: pd.DataFrame,
    model: object,
) -> pd.DataFrame:
    missing_features = [
        feature for feature in MODEL_FEATURES if feature not in events
    ]
    if missing_features:
        raise ValueError(f"Missing model features: {missing_features}")

    probabilities = model.predict_proba(events[MODEL_FEATURES])
    classes = list(model.classes_)
    try:
        failure_class_index = classes.index(1)
    except ValueError as error:
        raise ValueError("Model has no positive class labelled 1") from error

    predictions = events.copy()
    predictions["model_failure_probability"] = np.round(
        probabilities[:, failure_class_index],
        decimals=PROBABILITY_DECIMALS,
    )
    for threshold in ML_THRESHOLDS:
        predictions[f"random_forest_alert_{threshold:.2f}"] = (
            predictions["model_failure_probability"] >= threshold
        ).astype(int)

    return predictions


def build_scenario_metrics(predictions: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for scenario_type, group in predictions.groupby(
        "scenario_type",
        sort=False,
    ):
        for method, alert_column in METHOD_COLUMNS.items():
            rows.append(
                {
                    "scenario_type": scenario_type,
                    "method": method,
                    **classification_metrics(
                        group["actual_failure"],
                        group[alert_column],
                    ),
                }
            )

    return pd.DataFrame(rows)


def build_run_metrics(predictions: pd.DataFrame) -> pd.DataFrame:
    synthetic = predictions[predictions["source"] == "synthetic"]
    rows: list[dict[str, object]] = []

    for (scenario_id, scenario_type), group in synthetic.groupby(
        ["scenario_id", "scenario_type"],
        sort=True,
    ):
        group = group.sort_values("timestep")
        failure_steps = group.loc[
            group["actual_failure"] == 1,
            "timestep",
        ]
        failure_onset_step = (
            int(failure_steps.min()) if not failure_steps.empty else -1
        )

        for method, alert_column in METHOD_COLUMNS.items():
            alert_steps = group.loc[
                group[alert_column] == 1,
                "timestep",
            ]
            first_alert_step = (
                int(alert_steps.min()) if not alert_steps.empty else -1
            )
            alert_values = group[alert_column].astype(bool)
            consecutive_alert_pairs = int(
                (alert_values & alert_values.shift(fill_value=False)).sum()
            )
            has_onset = failure_onset_step >= 0
            has_alert = first_alert_step >= 0
            lead_steps = (
                failure_onset_step - first_alert_step
                if has_onset and has_alert
                else np.nan
            )

            rows.append(
                {
                    "scenario_id": scenario_id,
                    "scenario_type": scenario_type,
                    "method": method,
                    "events": int(len(group)),
                    "failure_events": int(group["actual_failure"].sum()),
                    "alert_count": int(group[alert_column].sum()),
                    "first_alert_step": first_alert_step,
                    "failure_onset_step": failure_onset_step,
                    "lead_steps": lead_steps,
                    "preventive_alert": int(
                        has_onset
                        and has_alert
                        and first_alert_step < failure_onset_step
                    ),
                    "detected_by_onset": int(
                        has_onset
                        and has_alert
                        and first_alert_step <= failure_onset_step
                    ),
                    "consecutive_alert_pairs": consecutive_alert_pairs,
                }
            )

    return pd.DataFrame(rows)


def build_failure_mode_metrics(predictions: pd.DataFrame) -> pd.DataFrame:
    failures = predictions[
        (predictions["scenario_type"] == "mixed_failure_holdout")
        & (predictions["actual_failure"] == 1)
    ]
    rows: list[dict[str, object]] = []

    for failure_mode, group in failures.groupby("failure_mode", sort=True):
        for method, alert_column in METHOD_COLUMNS.items():
            true_positives = int(group[alert_column].sum())
            failure_events = int(len(group))
            rows.append(
                {
                    "failure_mode": failure_mode,
                    "method": method,
                    "failure_events": failure_events,
                    "true_positives": true_positives,
                    "false_negatives": failure_events - true_positives,
                    "recall": _safe_rate(
                        true_positives,
                        failure_events,
                    ),
                }
            )

    return pd.DataFrame(rows)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_handle:
        for block in iter(lambda: file_handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _portable_path(path: Path) -> str:
    """Return a repository-relative path without leaking local directories."""
    resolved_path = path.resolve()
    try:
        return resolved_path.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return resolved_path.name


def build_metadata(
    *,
    events_path: Path,
    model_path: Path,
    model_source_label: str,
) -> dict[str, object]:
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "design_status": (
            "exploratory revision after pilot inference; "
            "not preregistered confirmatory evidence"
        ),
        "events_path": _portable_path(events_path),
        "events_sha256": _sha256(events_path),
        "model_path": _portable_path(model_path),
        "model_sha256": _sha256(model_path),
        "model_source_label": model_source_label,
        "engineering_threshold": {
            "signal": (
                "Process temperature [K] - Air temperature [K]"
            ),
            "operator": "<",
            "value": 8.6,
            "unit": "K",
        },
        "random_forest_probability_thresholds": list(ML_THRESHOLDS),
        "saved_probability_decimal_places": PROBABILITY_DECIMALS,
        "versions": {
            "scikit_learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "joblib": joblib.__version__,
        },
    }


def _format_number(value: object) -> str:
    if isinstance(value, (float, np.floating)):
        return f"{float(value):.3f}"
    return str(value)


def _markdown_table(
    frame: pd.DataFrame,
    columns: list[str],
) -> str:
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join("---" for _ in columns) + " |"
    rows = [
        "| "
        + " | ".join(_format_number(row[column]) for column in columns)
        + " |"
        for _, row in frame[columns].iterrows()
    ]
    return "\n".join([header, separator, *rows])


def build_decision_summary(
    scenario_metrics: pd.DataFrame,
    run_metrics: pd.DataFrame,
) -> str:
    holdout = scenario_metrics[
        scenario_metrics["scenario_type"] == "mixed_failure_holdout"
    ].copy()
    holdout_table = _markdown_table(
        holdout,
        [
            "method",
            "true_positives",
            "false_positives",
            "false_negatives",
            "true_negatives",
            "recall",
            "precision",
            "false_positive_rate",
        ],
    )

    engineering = holdout[
        holdout["method"] == "engineering_threshold"
    ].iloc[0]
    rf_060 = holdout[
        holdout["method"] == "random_forest_0.60"
    ].iloc[0]

    slow_runs = run_metrics[
        run_metrics["scenario_type"] == "slow_process_drift"
    ]
    noise_runs = run_metrics[
        run_metrics["scenario_type"] == "sensor_noise"
    ]

    slow_engineering = slow_runs[
        slow_runs["method"] == "engineering_threshold"
    ]
    slow_rf = slow_runs[
        slow_runs["method"] == "random_forest_0.60"
    ]
    noise_engineering = noise_runs[
        noise_runs["method"] == "engineering_threshold"
    ]
    noise_rf = noise_runs[
        noise_runs["method"] == "random_forest_0.60"
    ]

    return f"""# Benchmark decision summary

## Result

The methods are useful in different conditions. The existing Random Forest at
0.60 is stronger on heterogeneous independent failure states, while the simple
temperature-gap rule reacts more directly to the controlled HDF drift. Isolated
sensor spikes should first be treated as a data-quality and persistence
problem, not as proof that ML is required.

## Mixed-failure holdout

{holdout_table}

At 0.60, the Random Forest reached recall
{rf_060['recall']:.3f} and precision {rf_060['precision']:.3f}, compared with
{engineering['recall']:.3f} recall and {engineering['precision']:.3f}
precision for the one-signal engineering threshold. This supports the narrower
claim that the model distinguishes mixed AI4I failure states better than this
specific baseline on the held-out snapshots.

## Slow process drift

The engineering threshold alerted in
{int((slow_engineering['alert_count'] > 0).sum())} of
{len(slow_engineering)} runs and detected the boundary by onset in
{int(slow_engineering['detected_by_onset'].sum())} runs. It produced
{int(slow_engineering['preventive_alert'].sum())} strictly preventive alerts:
the rule and the simulated HDF ground truth share the same gap boundary.

The Random Forest at 0.60 alerted in
{int((slow_rf['alert_count'] > 0).sum())} of {len(slow_rf)} runs. In this
controlled trajectory it provided no evidence of earlier warning.

## Sensor noise

The engineering threshold produced
{int(noise_engineering['alert_count'].sum())} false alerts across the safe
sensor-noise events. The Random Forest at 0.60 produced
{int(noise_rf['alert_count'].sum())}. This does not establish that ML is the
right fix: input validation, rate-of-change checks, or persistence logic may be
simpler and easier to audit.

## Limits

- AI4I provides machine-failure labels, not scrap labels, production counts,
  interventions, or financial outcomes.
- The holdout rows are independent snapshots, so they do not demonstrate alert
  lead time or preventive scrap reduction.
- Slow drift and sensor noise are controlled synthetic sequences.
- The sudden-failure pilot was replaced after observing that it did not
  distinguish the methods. This is an exploratory design revision, not a
  preregistered confirmatory experiment.
- No actual scrap reduction or ROI is claimed.
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate benchmark events with the existing model."
    )
    parser.add_argument(
        "--events-path",
        type=Path,
        default=DEFAULT_EVENTS_PATH,
    )
    parser.add_argument(
        "--model-path",
        type=Path,
        default=DEFAULT_MODEL_PATH,
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
    )
    parser.add_argument(
        "--model-source-label",
        default="provided model artifact",
    )
    args = parser.parse_args()

    events = pd.read_csv(args.events_path)
    model = joblib.load(args.model_path)
    predictions = add_model_predictions(events, model)
    scenario_metrics = build_scenario_metrics(predictions)
    run_metrics = build_run_metrics(predictions)
    failure_mode_metrics = build_failure_mode_metrics(predictions)
    metadata = build_metadata(
        events_path=args.events_path,
        model_path=args.model_path,
        model_source_label=args.model_source_label,
    )
    decision_summary = build_decision_summary(
        scenario_metrics,
        run_metrics,
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(
        args.output_dir / "event_predictions.csv",
        index=False,
        lineterminator="\n",
    )
    scenario_metrics.to_csv(
        args.output_dir / "scenario_metrics.csv",
        index=False,
        lineterminator="\n",
    )
    run_metrics.to_csv(
        args.output_dir / "run_metrics.csv",
        index=False,
        lineterminator="\n",
    )
    failure_mode_metrics.to_csv(
        args.output_dir / "failure_mode_metrics.csv",
        index=False,
        lineterminator="\n",
    )
    with (args.output_dir / "benchmark_metadata.json").open(
        "w",
        encoding="utf-8",
        newline="\n",
    ) as file_handle:
        json.dump(metadata, file_handle, indent=2)
        file_handle.write("\n")

    (args.output_dir / "decision_summary.md").write_text(
        decision_summary,
        encoding="utf-8",
        newline="\n",
    )

    print(f"Evaluated events: {len(predictions)}")
    print(f"Output: {args.output_dir}")
    print(
        scenario_metrics[
            [
                "scenario_type",
                "method",
                "true_positives",
                "false_positives",
                "false_negatives",
                "recall",
                "precision",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
