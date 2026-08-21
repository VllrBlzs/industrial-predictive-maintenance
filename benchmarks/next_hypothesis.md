# Next benchmark hypothesis

## Hypothesis

A hybrid decision layer that combines input validation, an auditable
engineering rule, and the existing Random Forest can reduce false alerts
without sacrificing mixed-failure detection.

## Why this follows from the current benchmark

- The Random Forest at `0.60` handled heterogeneous AI4I failure states better
  than the single temperature-gap rule.
- The engineering rule reacted directly to the controlled, known HDF boundary.
- Isolated sensor spikes exposed a data-quality problem that should not be
  solved by adding model complexity by default.

## Proposed confirmatory comparison

Compare four fixed approaches on a new deterministic evaluation set:

1. engineering threshold only;
2. Random Forest at `0.60` only;
3. input validation plus persistence logic;
4. hybrid routing: validation first, engineering rule for the known boundary,
   Random Forest for the remaining valid states.

Measure false positives, false negatives, recall, precision, first-alert step,
and duplicated alerts. Define the operating rules before examining the final
results.

## Stop condition

Do not implement this extension without either a real pilot dataset or a
specific buyer/discovery question that the comparison would answer. The
current portfolio demonstrator is already technically complete.
