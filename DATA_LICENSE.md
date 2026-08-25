# Data and Derived Artifact Licensing

## AI4I 2020 Predictive Maintenance Dataset

This repository includes a copy of the AI4I 2020 Predictive Maintenance
Dataset in:

```text
data/ai4i2020.csv
```

Official source:

- UCI Machine Learning Repository:
  https://archive.ics.uci.edu/dataset/601/ai4i
- DOI: https://doi.org/10.24432/C5HS5C
- License: Creative Commons Attribution 4.0 International
  (CC BY 4.0):
  https://creativecommons.org/licenses/by/4.0/

Recommended citation:

Repository copy verification:

- SHA-256: `DC6630CD9B1F0F853922FAD78A1B6436570D3F1EC863F1DD5C4340AC56BC8A8E`
- Verified byte-for-byte against the official UCI download on 2026-08-25.

> AI4I 2020 Predictive Maintenance Dataset [Dataset]. (2020).
> UCI Machine Learning Repository. https://doi.org/10.24432/C5HS5C.

The dataset is synthetic and does not contain proprietary production data
from an industrial customer.

## Derived Artifacts

The following repository artifacts were generated from, trained on, or
evaluated using the AI4I dataset:

- `models/random_forest_model.joblib`
- `models/training_report.json`
- `benchmarks/data/scenario_events.csv`
- files under `benchmarks/results/`
- benchmark figures under `docs/images/`

Redistribution of these artifacts should retain the dataset attribution above.
The inclusion of derived artifacts does not replace or override the original
dataset license.

## Project Code

Original source code and project documentation are licensed separately under
the MIT License in `LICENSE`.

Third-party software dependencies remain subject to their respective licenses.
