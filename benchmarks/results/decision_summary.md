# Benchmark decision summary

## Result

The methods are useful in different conditions. The existing Random Forest at
0.60 is stronger on heterogeneous independent failure states, while the simple
temperature-gap rule reacts more directly to the controlled HDF drift. Isolated
sensor spikes should first be treated as a data-quality and persistence
problem, not as proof that ML is required.

## Mixed-failure holdout

| method | true_positives | false_positives | false_negatives | true_negatives | recall | precision | false_positive_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| engineering_threshold | 30 | 126 | 38 | 1806 | 0.441 | 0.192 | 0.065 |
| random_forest_0.40 | 54 | 44 | 14 | 1888 | 0.794 | 0.551 | 0.023 |
| random_forest_0.60 | 51 | 15 | 17 | 1917 | 0.750 | 0.773 | 0.008 |
| random_forest_0.80 | 44 | 5 | 24 | 1927 | 0.647 | 0.898 | 0.003 |

At 0.60, the Random Forest reached recall
0.750 and precision 0.773, compared with
0.441 recall and 0.192
precision for the one-signal engineering threshold. This supports the narrower
claim that the model distinguishes mixed AI4I failure states better than this
specific baseline on the held-out snapshots.

## Slow process drift

The engineering threshold alerted in
20 of
20 runs and detected the boundary by onset in
20 runs. It produced
0 strictly preventive alerts:
the rule and the simulated HDF ground truth share the same gap boundary.

The Random Forest at 0.60 alerted in
0 of 20 runs. In this
controlled trajectory it provided no evidence of earlier warning.

## Sensor noise

The engineering threshold produced
60 false alerts across the safe
sensor-noise events. The Random Forest at 0.60 produced
0. This does not establish that ML is the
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
