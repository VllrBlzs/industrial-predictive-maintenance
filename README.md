# Industrial Predictive Maintenance ML & Automation System

End-to-end technical demonstrator combining machine learning, API integration,
workflow automation, persistent data storage, alert handling, and monitoring
for industrial failure-risk assessment.

> **Important:** This project uses the public synthetic AI4I 2020 Predictive
> Maintenance dataset. It is a technical demonstrator and is not presented as
> a production-validated predictive-maintenance system.
>
> Dataset source: [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/601/ai4i),
> licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
> See [DATA_LICENSE.md](DATA_LICENSE.md) for attribution and derived-artifact
> details.

---

## Overview

The goal of this project is to demonstrate how a machine-learning model can be
integrated into a broader operational workflow instead of remaining an
isolated notebook experiment.

The engineering decision is broader than choosing a model: when should a
complex pattern be handled by ML, when is a transparent physical rule enough,
and when should poor sensor data be rejected before either method is used?

The system converts machine operating parameters into an automated
risk-assessment process:

```text
Machine data
    ↓
Input validation
    ↓
Random Forest prediction
    ↓
FastAPI service
    ↓
n8n automation
    ↓
Risk-based routing
    ↓
PostgreSQL persistence
    ↓
Alert / cooldown logic
    ↓
Streamlit monitoring dashboard
```

The emphasis of the project is therefore not only model performance, but the
complete path from data to an automated technical action.

---

## Engineering Benchmark: When Does ML Actually Help?

The existing Random Forest was benchmarked against a simple engineering
threshold in three controlled conditions. The comparison uses the original
2,000-row AI4I holdout for mixed failures and 800 simulated sequential events
for slow drift and isolated sensor noise.

![Machine learning versus engineering rule benchmark](docs/images/ml-vs-rule-benchmark.png)

### Main result

| Scenario | Engineering threshold | Random Forest 0.60 | Engineering decision |
|---|---|---|---|
| Mixed-failure holdout | 44.1% recall, 19.2% precision, 126 false positives | 75.0% recall, 77.3% precision, 15 false positives | ML was stronger for heterogeneous patterns |
| Controlled slow HDF drift | Boundary detected in 20/20 runs | Alerted in 0/20 runs | A known physical limit was handled more directly by the rule |
| Isolated sensor noise | 60 false alerts | 0 false alerts | Validate the signal before adding model complexity |

The slow-drift ground truth and the engineering rule share the same documented
8.6 K boundary. The result therefore demonstrates direct rule behaviour, not
preventive lead time or independent proof that the rule is universally better.

### Random Forest operating-point trade-off

| Method | Recall | Precision | False positives | False negatives |
|---|---:|---:|---:|---:|
| Engineering threshold | 44.1% | 19.2% | 126 | 38 |
| Random Forest 0.40 | 79.4% | 55.1% | 44 | 14 |
| Random Forest 0.60 | 75.0% | 77.3% | 15 | 17 |
| Random Forest 0.80 | 64.7% | 89.8% | 5 | 24 |

The probability threshold is an operating decision, not a universal constant.
A false positive can create unnecessary inspection and alert fatigue, while a
false negative can leave a failure risk undetected. A real pilot must quantify
those consequences before selecting the threshold.

### Reproduce the benchmark

Run from the project root with the locked environment:

```powershell
python benchmarks\generate_scenarios.py
python benchmarks\evaluate_scenarios.py --model-path models\random_forest_model.joblib --model-source-label "repository model"
python -m pytest -q tests\test_scenario_generator.py tests\test_scenario_evaluator.py
```

Supporting material:

- [`benchmarks/scenario_design.md`](benchmarks/scenario_design.md) — assumptions
  and exploratory design revision;
- [`benchmarks/results/decision_summary.md`](benchmarks/results/decision_summary.md)
  — full comparison and limitations;
- [`benchmarks/results/scenario_metrics.csv`](benchmarks/results/scenario_metrics.csv)
  — machine-readable metrics;
- [`benchmarks/next_hypothesis.md`](benchmarks/next_hypothesis.md) — the next
  testable hypothesis, intentionally not implemented yet.

This benchmark does **not** establish real scrap reduction, preventive lead
time, production ROI, or industrial validity.

---

## Main Technologies

The demonstrator currently uses:

- Python
- pandas
- scikit-learn
- Random Forest
- FastAPI
- Pydantic
- n8n
- PostgreSQL
- psycopg
- Streamlit
- Docker
- Docker Compose
- Cloudflare Quick Tunnel
- pytest

---

## System Preview

### Monitoring Dashboard

![Monitoring dashboard](docs/images/dashboard_overview.png)

### Automation Workflow

![n8n automation workflow](docs/images/n8n-workflow.png)

### FastAPI Interface

![FastAPI Swagger interface](docs/images/swagger-api.png)

### Docker Services

![Docker services](docs/images/docker-services.png)

For a more detailed technical description, see
[`docs/architecture.md`](docs/architecture.md).

## System Architecture

The external automation workflow communicates with the locally hosted API
through a temporary Cloudflare Quick Tunnel.

```text
                     n8n Cloud
                        |
                        |
                Cloudflare Tunnel
                        |
                        v
               +----------------+
               |    FastAPI     |
               |    ML API      |
               +-------+--------+
                       |
             +---------+---------+
             |                   |
             v                   v
      Random Forest          PostgreSQL
       prediction            persistence
                                 |
                       +---------+---------+
                       |                   |
                       v                   v
              prediction_history      alert_state
                       |
                       v
                FastAPI read API
                       |
                       v
             Streamlit Dashboard
```

The local application stack is orchestrated with Docker Compose.

```text
Docker Compose
│
├── api
│   ├── FastAPI
│   ├── saved ML pipeline
│   └── API-key authentication
│
├── db
│   └── PostgreSQL
│
└── dashboard
    └── Streamlit
```

The dashboard communicates with the API through the internal Docker network.

---

# Machine Learning

## Dataset

The project uses the:

**AI4I 2020 Predictive Maintenance Dataset**

Dataset size:

- 10,000 observations
- 339 machine failures
- 3.39% failure rate
- 9,661 non-failure observations

The dataset is highly imbalanced.

Because of this, overall accuracy alone is not an appropriate performance
metric. A classifier predicting every machine as healthy would already achieve
very high accuracy while detecting no failures.

---

## Input Features

The deployed model uses six operational inputs:

- `Type`
- `Air temperature [K]`
- `Process temperature [K]`
- `Rotational speed [rpm]`
- `Torque [Nm]`
- `Tool wear [min]`

Identifier columns and explicit failure-indicator columns were excluded from
the model input.

This was done to avoid target leakage.

---

## Data Preparation

The model uses a scikit-learn pipeline.

Categorical preprocessing:

```text
Type
↓
OneHotEncoder
```

Numerical preprocessing:

```text
Air temperature
Process temperature
Rotational speed
Torque
Tool wear
↓
StandardScaler
```

The preprocessing pipeline is stored together with the classifier, which
means prediction requests do not require separate manual preprocessing.

---

## Models Evaluated

The development process included multiple classifiers, including:

- Logistic Regression
- Decision Tree
- Random Forest

The final demonstrator model is a tuned Random Forest classifier.

---

## Final Random Forest Configuration

The reproducible training script uses:

```text
n_estimators       = 200
max_depth          = None
min_samples_split  = 10
min_samples_leaf   = 5
max_features       = None
class_weight       = balanced_subsample
random_state       = 42
```

The train/test split is:

```text
80% training
20% testing
```

with stratification on the target variable.

Random state:

```text
42
```

---

## Model Version

Current deployed model version:

```text
1.0.0
```

The production inference file currently used by the API is:

```text
models/random_forest_model.joblib
```

The training script writes a local retraining artifact to:

```text
models/random_forest_model_retrained.joblib
```

This generated artifact is ignored by Git.

The automated reproducibility test retrains the complete pipeline in memory
and verifies that it produces the same prediction probabilities as the stored
reference model.

---

## Decision Threshold

The binary failure threshold is:

```text
0.60
```

A failure prediction is therefore generated when:

```text
failure_probability >= 0.60
```

---

## Risk Levels

The model probability is also translated into four operational risk levels.

| Failure probability | Risk level |
|---|---|
| `< 0.30` | Low |
| `0.30 – < 0.60` | Medium |
| `0.60 – < 0.80` | High |
| `>= 0.80` | Critical |

These risk bands are demonstrator decision rules.

Only the binary decision threshold has been evaluated as part of the model
development process. The operational risk categories are not validated
maintenance policies.

---

## Final Model Evaluation

Evaluation of model version `1.0.0` at threshold `0.60`:

| Metric | Result |
|---|---:|
| Precision | 0.7727 |
| Recall | 0.7500 |
| F1-score | 0.7612 |
| Average Precision | 0.8231 |
| True Positives | 51 |
| False Positives | 15 |
| False Negatives | 17 |
| True Negatives | 1917 |

The evaluation was performed on the project's stratified 20% test split.

These metrics describe performance on the synthetic AI4I dataset and should
not be interpreted as validated real-world predictive-maintenance
performance.

---

## Reproducible Training

The model can be retrained from the project root with:

```powershell
python -m src.train
```

The training script:

1. loads the AI4I dataset;
2. selects the six model features;
3. creates a stratified 80/20 split;
4. constructs the preprocessing pipeline;
5. trains the Random Forest;
6. evaluates the model at threshold `0.60`;
7. saves the retrained model;
8. generates a JSON training report.

Generated files:

```text
models/random_forest_model_retrained.joblib
models/training_report.json
```

The retrained model is a local verification artifact and is ignored by Git.
The training report remains versioned as reproducibility evidence.

---

# Prediction Logic

The reusable inference logic is located in:

```text
src/predict.py
```

Prediction flow:

```text
machine input
↓
pandas DataFrame
↓
saved preprocessing + Random Forest pipeline
↓
failure probability
↓
0.60 binary threshold
↓
risk classification
↓
structured result
```

Example internal result:

```json
{
  "failure_probability": 0.72,
  "prediction": 1,
  "risk_level": "high",
  "threshold": 0.6
}
```

The FastAPI layer adds the model version to the external API response.

---

# FastAPI Service

The trained model is exposed through a FastAPI application.

The API is located in:

```text
src/api.py
```

---

## API Endpoints

### Service endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | Basic service status |
| `GET` | `/health` | Health check |
| `GET` | `/model-info` | Model metadata |

### Prediction endpoint

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/predict` | Generate failure-risk prediction |

### Prediction history

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/prediction-history` | Store prediction in PostgreSQL |
| `GET` | `/prediction-history` | Read stored prediction history |

### Alert state

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/alert-state/{machine_id}` | Read alert state for one machine |
| `PUT` | `/alert-state/{machine_id}` | Insert/update alert state |
| `GET` | `/alert-states` | Read all alert states |

---

## Example Prediction Request

```json
{
  "Type": "M",
  "air_temperature": 300.0,
  "process_temperature": 310.0,
  "rotational_speed": 1450,
  "torque": 50.0,
  "tool_wear": 180
}
```

Example response:

```json
{
  "failure_probability": 0.72,
  "prediction": 1,
  "risk_level": "high",
  "threshold": 0.6,
  "model_version": "1.0.0"
}
```

The exact probability depends on the supplied machine state.

---

# Input Validation

Incoming prediction requests are validated with Pydantic.

Machine type must be one of:

```text
L
M
H
```

Physical validation currently includes:

```text
air_temperature > 0
process_temperature > 0
rotational_speed > 0
torque >= 0
tool_wear >= 0
```

Requests containing invalid or missing data are rejected before inference.

Examples of tested invalid inputs:

- unsupported machine type;
- negative rotational speed;
- zero rotational speed;
- missing torque;
- negative torque;
- zero air temperature.

Zero torque and zero tool wear are currently accepted by the schema.

---

# API Authentication

Protected API endpoints require an API key.

Header:

```text
X-API-Key
```

The API-key validation is implemented in:

```text
src/auth.py
```

The secret is read from an environment variable and is not stored directly in
the source code.

The application rejects:

- missing API keys;
- invalid API keys.

Secret comparison uses a constant-time comparison function.

---

# n8n Automation

The prediction API is integrated with an n8n workflow.

The main workflow:

```text
Manual machine input
↓
FastAPI /predict
↓
prediction logging
↓
risk-level switch
↓
LOW / MEDIUM / HIGH / CRITICAL action
```

The current project uses a manual trigger for controlled demonstration and
testing.

---

## Low Risk

Low-risk result:

```text
Action:
Log only

Maintenance priority:
none
```

No maintenance alert is sent.

---

## Medium Risk

Medium-risk result:

```text
Action:
Add to monitoring list

Maintenance priority:
normal
```

No immediate email alert is sent.

---

## High Risk

High-risk result:

```text
Action:
Create maintenance warning

Maintenance priority:
high
```

Before an email is sent, the workflow checks the PostgreSQL-backed alert
state through the API.

---

## Critical Risk

Critical-risk result:

```text
Action:
Immediate maintenance warning

Maintenance priority:
critical
```

Critical alerts use the same persisted cooldown mechanism as high-risk alerts.

---

# Alert Cooldown

Repeated HIGH and CRITICAL alerts are limited by a machine-specific cooldown.

Current cooldown:

```text
30 minutes
```

Flow:

```text
HIGH / CRITICAL prediction
↓
GET current alert state
↓
check last_alert_time
↓
recent alert?
├── YES → no new email
└── NO  → send alert
             ↓
       update alert state
```

Cooldown condition:

```text
no previous alert
OR
current time - last alert time >= 30 minutes
```

The state is stored in PostgreSQL rather than only in workflow memory.

This allows the alert state to survive normal workflow executions and
container restarts.

---

# Email Alerts

The workflow supports:

- HIGH-risk maintenance-warning email;
- CRITICAL-risk maintenance-warning email;
- system-error email when the ML API cannot be reached.

Alert messages include operational information such as:

- risk level;
- failure probability;
- torque;
- tool wear;
- rotational speed;
- air temperature;
- process temperature;
- recommended automation action;
- maintenance priority.

---

# API Failure Handling

The primary n8n prediction request includes retry behavior.

If the prediction API cannot be reached:

```text
HTTP request
↓
retry attempts
↓
request still fails
↓
error output
↓
System Error Context
↓
system-error email
↓
Stop and Error
```

The normal prediction branch is therefore separated from the error branch.

If no prediction is generated, the workflow does not treat the failed API
response as a valid ML result.

---

# PostgreSQL Persistence

Persistent system data is stored in PostgreSQL.

The PostgreSQL container is managed by Docker Compose.

Database initialization is defined in:

```text
db/init.sql
```

---

## prediction_history

The `prediction_history` table stores prediction audit information.

Stored values include:

- timestamp;
- machine ID;
- failure probability;
- risk level;
- binary prediction;
- decision threshold;
- torque;
- tool wear;
- rotational speed;
- model version.

This creates a traceable history of model outputs.

---

## alert_state

The `alert_state` table stores one current alert state per machine.

Stored values include:

- machine ID;
- last alert timestamp;
- last alert risk level;
- last alert probability.

The machine ID is the primary key.

The FastAPI layer performs an SQL upsert when an alert state must be updated.

---

# Data Persistence

PostgreSQL uses a Docker named volume.

This means database information survives normal:

```text
container restart
```

and:

```text
docker compose down
docker compose up
```

cycles.

The technical acceptance process explicitly verified database persistence.

---

# Streamlit Dashboard

The project includes a Streamlit monitoring dashboard.

Location:

```text
dashboard/app.py
```

The dashboard does not directly connect to PostgreSQL.

Instead:

```text
Streamlit
↓
FastAPI
↓
PostgreSQL
```

This keeps database access behind the application API layer.

---

## Dashboard Features

The current dashboard provides:

- machine selector;
- current risk level;
- latest failure probability;
- binary prediction;
- latest alert state;
- latest alert probability;
- latest alert timestamp;
- failure-probability history;
- risk distribution;
- prediction-history table;
- threshold information;
- model-version information.

The dashboard automatically refreshes every:

```text
10 seconds
```

---

# Docker

The project uses Docker for portable application execution.

Separate images are used for:

```text
FastAPI API
Streamlit dashboard
```

PostgreSQL uses the official PostgreSQL container image.

---

## Docker Compose

The complete local stack is defined in:

```text
compose.yaml
```

Current services:

```text
api
dashboard
db
```

---

## Health-Aware Startup Order

Startup dependencies are configured so that services start in a controlled
order.

```text
PostgreSQL
↓
database health check
↓
FastAPI
↓
API health check
↓
Streamlit dashboard
```

The API waits for PostgreSQL to become healthy.

The dashboard waits for the API to become healthy.

---

# Environment Configuration

Local secrets and configuration are stored in:

```text
.env
```

The real `.env` file must never be committed.

A public template is provided:

```text
.env.example
```

Expected variables:

```text
API_KEY=

POSTGRES_DB=predictive_maintenance
POSTGRES_USER=pm_user
POSTGRES_PASSWORD=
POSTGRES_HOST=db
POSTGRES_PORT=5432
```

A new installation should create its own `.env` file using `.env.example` as
the template.

---

# Running the System

## Requirements

Recommended local environment:

- Docker Desktop / Docker Engine
- Docker Compose
- Git
- PowerShell for the included Windows helper scripts

Python is also required if the model is trained or the automated tests are
executed outside Docker.

---

## Start with Docker Compose

From the project root:

```powershell
docker compose up -d --wait --wait-timeout 90
```

Check status:

```powershell
docker compose ps
```

Expected services:

```text
predictive-maintenance-api
predictive-maintenance-dashboard
predictive-maintenance-db
```

---

## Local URLs

FastAPI:

```text
http://127.0.0.1:8000
```

Swagger / OpenAPI documentation:

```text
http://127.0.0.1:8000/docs
```

Streamlit dashboard:

```text
http://127.0.0.1:8501
```

FastAPI health endpoint:

```text
http://127.0.0.1:8000/health
```

Streamlit health endpoint:

```text
http://127.0.0.1:8501/_stcore/health
```

---

# Windows Helper Scripts

The repository includes:

```text
start-system.ps1
stop-system.ps1
```

If local PowerShell execution policy prevents running scripts, it can be
temporarily enabled for the current PowerShell process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
```

Start the system:

```powershell
.\start-system.ps1
```

Stop the system:

```powershell
.\stop-system.ps1
```

The process-scoped execution-policy change does not permanently modify the
machine-wide setting.

---

# External Demo Connectivity

The current demonstration setup uses Cloudflare Quick Tunnel to expose the
local FastAPI service to n8n Cloud.

Example command:

```powershell
cloudflared tunnel --url http://localhost:8000
```

The generated URL is temporary and can change after restarting the tunnel.

The n8n HTTP Request nodes must therefore use the current tunnel hostname.

This is intentionally treated as a development/demo mechanism.

A stable production deployment would require a permanent deployment strategy
rather than a temporary Quick Tunnel.

---

# Automated Tests

Automated tests are located in:

```text
tests/
```

Run from the project root:

```powershell
python -m pytest -q
```

Current automated test suite:

```text
31 tests: 21 core-system tests and 10 benchmark tests
```

Current status:

```text
Core system: 21 passed during technical acceptance
Benchmark:   10 passed in the locked benchmark environment
```

Known warning policy:

- `pytest.ini` filters one upstream `DeprecationWarning` emitted by `joblib==1.5.3` while loading NumPy arrays with `numpy==2.5.1`.
- The filter is limited to `joblib.numpy_pickle`; all other warnings remain visible.
- Revalidate or remove the filter whenever either dependency is upgraded.

---

## Test Coverage

The automated suite covers:

### Model inference

- model loading;
- prediction structure;
- probability bounds;
- threshold logic;
- risk-level logic;
- deterministic prediction;
- expected prediction output keys.

### API

- health endpoint;
- model-info endpoint;
- valid prediction;
- unsupported machine type;
- negative rotational speed;
- zero rotational speed;
- missing torque;
- negative torque;
- zero torque;
- zero tool wear;
- zero air temperature;
- agreement between direct model inference and API inference;
- missing API key;
- incorrect API key.

### Reproducibility

The retrained Random Forest is compared with the stored reference model using
the same test split.

Prediction probabilities are checked for numerical equivalence.

### Engineering benchmark

- deterministic generation of 2,800 benchmark events;
- original 2,000-row mixed-failure holdout composition;
- controlled slow-drift boundary crossing;
- isolated sensor-noise events;
- classification and run-level metrics;
- portable metadata paths without local-directory disclosure.

---

# Technical Acceptance Testing

In addition to automated unit/API tests, the complete demonstrator was tested
as an integrated system.

The acceptance checklist is stored in:

```text
ACCEPTANCE_TEST.md
```

Current technical acceptance status:

```text
PASS
```

---

## Accepted Core-System Behavior

Verified:

- FastAPI healthy;
- Streamlit healthy;
- PostgreSQL healthy;
- Docker Compose cold start;
- PostgreSQL persistence;
- API authentication;
- invalid input rejection;
- automated test suite;
- LOW routing;
- MEDIUM routing;
- HIGH routing;
- CRITICAL routing;
- HIGH cooldown;
- CRITICAL cooldown;
- API failure handling;
- system-error email;
- PostgreSQL prediction logging;
- PostgreSQL alert-state persistence;
- dashboard refresh.

---

# Failure and Recovery Testing

The system was deliberately tested under component failures.

Examples include:

### FastAPI unavailable

Expected behavior:

```text
n8n request fails
↓
retry
↓
error handling
↓
system-error notification
```

### PostgreSQL unavailable

Expected behavior:

```text
ML inference may still execute
↓
database-dependent operation fails
↓
dashboard cannot retrieve persisted data
```

After database recovery, stored data becomes available again.

### Container restart

PostgreSQL records remain available after normal container and Compose
restart cycles.

---

# Project Structure

```text
industrial-predictive-maintenance/
│
├── benchmarks/
│   ├── data/
│   │   └── scenario_events.csv
│   ├── results/
│   │   ├── benchmark_metadata.json
│   │   ├── decision_summary.md
│   │   ├── event_predictions.csv
│   │   ├── failure_mode_metrics.csv
│   │   ├── run_metrics.csv
│   │   └── scenario_metrics.csv
│   ├── evaluate_scenarios.py
│   ├── generate_scenarios.py
│   ├── next_hypothesis.md
│   └── scenario_design.md
│
├── dashboard/
│   └── app.py
│
├── data/
│   └── ai4i2020.csv
│
├── db/
│   └── init.sql
│
├── docs/
│   ├── images/
│   │   └── ml-vs-rule-benchmark.png
│   ├── architecture.md
│   └── case-study.md
│
├── models/
│   ├── random_forest_model.joblib
│   └── training_report.json
│
├── notebooks/
│   └── 01_data_exploration.ipynb
│
├── src/
│   ├── __init__.py
│   ├── api.py
│   ├── auth.py
│   ├── config.py
│   ├── db.py
│   ├── predict.py
│   ├── schemas.py
│   └── train.py
│
├── tests/
│   ├── test_api.py
│   ├── test_predict.py
│   ├── test_reproducibility.py
│   ├── test_scenario_evaluator.py
│   └── test_scenario_generator.py
│
├── .dockerignore
├── .env.example
├── .gitignore
├── ACCEPTANCE_TEST.md
├── compose.yaml
├── Dockerfile
├── Dockerfile.dashboard
├── README.md
├── requirements-api.txt
├── requirements-dashboard.txt
├── requirements-dev.txt
├── requirements.txt
├── start-system.ps1
└── stop-system.ps1
```

---

# Main Source Files

## `src/train.py`

Reproducible training pipeline.

Responsibilities:

- dataset loading;
- feature selection;
- preprocessing;
- model training;
- evaluation;
- model export;
- training-report generation.

---

## `src/predict.py`

Reusable inference logic.

Responsibilities:

- model loading;
- failure-probability calculation;
- binary threshold;
- risk-level assignment.

---

## `src/api.py`

FastAPI application.

Responsibilities:

- prediction endpoint;
- model metadata;
- health endpoint;
- prediction-history API;
- alert-state API.

---

## `src/auth.py`

API-key authentication.

---

## `src/db.py`

PostgreSQL access layer.

Responsibilities:

- database connection;
- prediction insert;
- prediction-history retrieval;
- alert-state retrieval;
- alert-state upsert;
- alert-state list retrieval.

---

## `src/schemas.py`

Pydantic request and response schemas.

---

## `dashboard/app.py`

Streamlit monitoring interface.

---

# Requirements Files

The project separates runtime dependencies by component.

API dependencies:

```text
requirements-api.txt
```

Dashboard dependencies:

```text
requirements-dashboard.txt
```

Development/test dependencies:

```text
requirements-dev.txt
```

A broader local environment snapshot is also available in:

```text
requirements-lock.txt
```

---

# Security Considerations

The project includes several basic security measures.

### Secrets

Real secrets are stored in:

```text
.env
```

and excluded from version control.

### API authentication

Protected API routes require:

```text
X-API-Key
```

### Database exposure

PostgreSQL is not published directly as a host-accessible application port in
the Compose configuration.

Application components communicate with it through the Docker network.

### n8n credentials

Raw workflow exports can contain:

- credential metadata;
- local workflow identifiers;
- temporary tunnel hostnames;
- personal configuration.

Raw development workflow exports should therefore be sanitized before public
distribution.

---

# Known Limitations

This project deliberately has a limited scope.

## Synthetic data

The AI4I 2020 dataset is synthetic.

The model has not been trained or validated on operational data from a real
factory.

---

## No real failure-outcome feedback loop

The current demonstrator stores predictions and alert states, but it does not
receive confirmed real-world maintenance outcomes.

Therefore it cannot currently measure production false-positive or
false-negative rates over time.

---

## Threshold economics are unknown

The business cost of:

```text
false alarm
```

versus:

```text
missed failure
```

has not been quantified for a real industrial process.

The threshold should therefore be adapted during a real pilot.

---

## Risk bands are prototype rules

The LOW / MEDIUM / HIGH / CRITICAL probability bands are operational
demonstrator rules.

They are not validated maintenance standards.

---

## No model-drift monitoring

The prototype does not currently include long-term:

- feature-distribution monitoring;
- prediction drift monitoring;
- model-performance degradation monitoring;
- automatic retraining.

---

## Temporary external tunnel

Cloudflare Quick Tunnel is used for development connectivity.

It has a temporary hostname and is not treated as a production deployment.

---

## No industrial validation

The project must not be interpreted as a safety-certified or
production-qualified industrial system.

---

# What This Project Demonstrates

The project demonstrates the ability to combine several engineering and
software layers into one working system.

```text
data understanding
↓
machine learning
↓
model evaluation
↓
reproducible training
↓
inference code
↓
REST API
↓
authentication
↓
workflow automation
↓
risk routing
↓
alert management
↓
persistent SQL storage
↓
monitoring dashboard
↓
Docker deployment
↓
testing and recovery handling
```

The core objective is not simply:

> "Train a machine-learning model."

The objective is:

> **Turn a model output into a measurable, automated, and observable technical
> workflow.**

---

# Potential Real-World Adaptation

A real industrial pilot would require additional work before deployment.

Typical next steps would include:

1. understanding the actual business or maintenance process;
2. auditing available machine and process data;
3. verifying data quality and labeling;
4. defining the economic cost of false alerts and missed failures;
5. adapting the model to real operational data;
6. defining validated alert thresholds;
7. integrating with existing company systems;
8. establishing production authentication and network security;
9. adding monitoring and operational ownership;
10. validating results during a controlled pilot.

The current project is intended to demonstrate the technical architecture
needed to support such a pilot.

---

# Possible B2B Use Cases

The architecture is not limited to predictive maintenance.

The same pattern can be adapted to problems such as:

- quality-risk classification;
- anomaly prioritization;
- maintenance prioritization;
- process monitoring;
- abnormal cycle-time detection;
- service-case prioritization;
- inventory-risk detection;
- production exception handling;
- automated technical reporting.

The reusable pattern is:

```text
operational data
↓
decision logic / ML
↓
API
↓
automation
↓
persistent audit trail
↓
action
↓
monitoring
```

---

# Project Status

Current technical demonstrator status:

```text
TECHNICAL ACCEPTANCE: PASS
```

Completed:

- machine-learning pipeline;
- reproducible training;
- saved model;
- FastAPI prediction service;
- API-key authentication;
- input validation;
- n8n integration;
- risk-based routing;
- PostgreSQL logging;
- machine alert-state persistence;
- alert cooldown;
- email notifications;
- API failure handling;
- Streamlit dashboard;
- Docker images;
- Docker Compose orchestration;
- cold-start testing;
- persistence testing;
- automated tests;
- technical acceptance testing;
- engineering-threshold versus Random Forest benchmark;
- deterministic benchmark data and result generation;
- benchmark limitations and exploratory design revision documentation.

The next project phase focuses on:

- B2B service definition;
- problem interviews with industrial prospects;
- discovery-led pilot scoping;
- validation with real operational data when available.

---

# Licensing

Original project code and documentation are available under the
[MIT License](LICENSE).

The included AI4I dataset and dataset-derived artifacts require the attribution
documented in [DATA_LICENSE.md](DATA_LICENSE.md).

Third-party dependencies remain under their respective licenses; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

# Disclaimer

This repository is an engineering and machine-learning demonstrator.

It does not claim to predict failures in real industrial equipment without
further validation.

Any real-world deployment would require:

- real production data;
- domain-specific validation;
- operational risk analysis;
- cybersecurity review;
- system integration;
- monitoring;
- human ownership of maintenance decisions.
