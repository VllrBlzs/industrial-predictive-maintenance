# Scrap-reduction scenario benchmark

## Decision question

When does the existing ML service provide a useful failure signal, and when is
a simple engineering threshold or data-quality control more useful?

This benchmark does **not** estimate real factory savings. It combines the
original model's deterministic holdout split with controlled synthetic stress
tests. The output supports a method comparison, not a claim of measured scrap
reduction.

## Exploratory design revision

The first pilot included a synthetic sudden failure whose inputs contained no
precursor. Neither the Random Forest nor the threshold produced useful alerts,
so that scenario could not distinguish the methods. It was replaced after the
pilot with the original 2,000-row mixed-failure holdout.

This revision is exploratory and must be disclosed with the results. It did
not add a fourth scenario, retrain the model, or introduce another model
family.

## Dataset limitation

AI4I 2020 contains 10,000 independent tabular operating states. It is not a
recorded machine time series, and it contains no production count, scrap cost,
intervention log, or actual alert lead time. The 2,000 holdout rows therefore
support classification metrics only. Sequential behaviour in the other two
scenarios is simulated and must always be described as such.

The heat-dissipation stress test uses the documented AI4I condition: failure
is present when the process-to-air temperature difference is below 8.6 K and
rotational speed is below 1,380 rpm.

Source: https://archive.ics.uci.edu/dataset/601/ai4i

## Compared approaches

Only two approaches are compared:

1. **Engineering threshold baseline** — alert when the observed
   process-to-air temperature difference is below 8.6 K. This is deliberately
   a simple, single-signal rule.
2. **Existing Random Forest** — use the current model without retraining and
   evaluate probability operating points 0.40, 0.60, and 0.80.

The three ML probability thresholds are operating settings of one model, not
three separate methods.

## Scenarios

### 1. Mixed-failure holdout

- Reproduce the model's original stratified 80/20 split with random state 42.
- Use all 2,000 untouched holdout states, including normal states and TWF, HDF,
  PWF, OSF, and RNF failure modes.
- Treat every row as an independent snapshot, not a time step.
- Main question: how do recall, precision, false positives, and false
  negatives change between the simple rule and the three ML operating points?

### 2. Slow process drift

- The temperature difference decreases gradually from a safe state to the
  AI4I heat-dissipation failure region.
- Rotational speed remains below 1,380 rpm so the temperature trend drives
  failure onset.
- Ground truth becomes positive when both documented HDF conditions are true.
- Main question: does the ML probability provide preventive lead steps before
  the failure boundary, or does the simple threshold react more directly?

### 3. Sensor noise

- The physical process remains safe.
- Three isolated air-temperature sensor spikes are injected into each run.
- The spikes can push the observed temperature difference below the simple
  threshold while ground truth remains normal.
- Main question: which method produces fewer false alerts, and would input
  validation or persistence logic be more valuable than ML?

## Default experiment size

- 2,000 independent AI4I holdout snapshots
- 20 slow-drift runs × 20 one-minute steps
- 20 sensor-noise runs × 20 one-minute steps
- 2,800 total events, including 800 simulated sequential events
- deterministic random seed: 42

## Metrics

- event-level true positives, false positives, false negatives, true negatives
- precision, recall, and false-positive rate
- failure-mode counts on the mixed holdout
- first-alert step on simulated runs
- lead steps relative to simulated failure onset
- alert count and duplicated/consecutive alerts

## Business assumptions reserved for a later scrap proxy

These would be scenario inputs, not measured factory facts:

- synthetic sample interval: 1 minute
- illustrative throughput: 10 pieces per minute
- an alert is preventive only if it occurs before failure onset
- intervention success cases: 30%, 60%, and 90%

Any later output may report **estimated avoided scrap under stated
assumptions**. It must not claim actual cost reduction or validated factory
savings.

## Hard stops

- exactly three scenario types
- no new model family
- no retraining for these scenarios
- no real-savings claim
- no temporal-performance claim for the independent holdout snapshots
- no temporal-performance claim beyond the controlled synthetic sequences
