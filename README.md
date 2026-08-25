# Industrial Predictive Maintenance ML & Automation System

End-to-end technical demonstrator that turns machine operating data into a
validated failure-risk prediction, an auditable API response, automated risk
routing, persistent history, alerts, and a monitoring dashboard.

[Quick start](#quick-start) · [Architecture](#architecture) ·
[Benchmark](#engineering-benchmark) · [API](#api-interface) ·
[Testing](#testing-and-reproducibility) · [Limitations](#limitations)

> **Scope:** This project uses the public synthetic AI4I 2020 Predictive
> Maintenance dataset. It demonstrates engineering and software integration;
> it is not a production-validated or safety-certified maintenance system.
> The dataset is provided by the
> [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/601/ai4i)
> under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
> Attribution and artifact details are recorded in
> [DATA_LICENSE.md](DATA_LICENSE.md).

## What the system demonstrates

The project goes beyond training a model in a notebook. It implements the
complete path from an operating state to an observable technical action:

```text
Machine state
    → schema and basic numeric-bound validation
    → saved preprocessing + Random Forest inference
    → probability, binary prediction and risk level
    → authenticated FastAPI interface
    → optional n8n routing and alert handling
    → PostgreSQL audit history and alert state
    → Streamlit monitoring dashboard
```

Core capabilities:

**Stack:** Python 3.14 · pandas · scikit-learn · FastAPI · Pydantic ·
PostgreSQL · psycopg · Streamlit · n8n · Docker Compose · pytest

| Area | Implemented capability |
|---|---|
| Machine learning | Reproducible scikit-learn pipeline and versioned model |
| Decision interface | Probability, threshold, prediction and risk level |
| API | FastAPI, Pydantic validation and API-key protection |
| Automation | n8n risk routing, retries, alert cooldown and email branches |
| Persistence | PostgreSQL prediction history and machine alert state |
| Monitoring | Streamlit dashboard using API read endpoints |
| Deployment | Health-aware Docker Compose stack |
| Verification | Automated tests, end-to-end smoke test and benchmark artifacts |

### Verified baseline

| Evidence | Result |
|---|---|
| Automated regression suite | `32 passed` |
| Docker end-to-end check | API, dashboard and PostgreSQL healthy |
| Prediction smoke test | Authenticated prediction returned a structured result |
| Persistence smoke test | Prediction stored and read back through the API |
| Dashboard smoke test | Stored machine record rendered in the dashboard |
| Reproducibility test | Pipeline retrained in memory and matched the reference model |
| Benchmark | 2,800 deterministic evaluation events |

The detailed acceptance checklist is available in
[ACCEPTANCE_TEST.md](ACCEPTANCE_TEST.md).

## Preview

### Monitoring dashboard

![Predictive-maintenance dashboard showing a controlled risk progression](docs/images/dashboard_overview.png)

*Controlled portfolio demonstration using model-derived records across all four
risk bands. These records are not production telemetry.*

### Engineering benchmark

![Machine learning versus engineering rule benchmark](docs/images/ml-vs-rule-benchmark.png)

Additional system views are included in
[docs/architecture.md](docs/architecture.md#system-views).

## Quick start

The fastest supported path runs the API, PostgreSQL and dashboard with Docker
Compose. The optional n8n workflow is external to this stack and is not
required for the local health check or prediction API.

### Prerequisites

- Git;
- Docker Desktop or Docker Engine with Docker Compose;
- PowerShell for the commands below.

### 1. Clone and configure

```powershell
git clone https://github.com/VllrBlzs/industrial-predictive-maintenance.git
cd industrial-predictive-maintenance
Copy-Item .env.example .env
```

Open `.env` and replace both placeholder secrets:

```text
API_KEY=replace-with-your-api-key
POSTGRES_PASSWORD=replace-with-your-database-password
```

The remaining database values in `.env.example` work with the supplied
Compose configuration. Never commit the real `.env` file.

### 2. Build and start

```powershell
docker compose up -d --build --wait --wait-timeout 90
docker compose ps
```

Expected services:

| Service | Expected state | Host access |
|---|---|---|
| `db` | healthy | not published |
| `api` | healthy | `http://127.0.0.1:8000` |
| `dashboard` | healthy | `http://127.0.0.1:8501` |

Useful URLs:

| Interface | URL |
|---|---|
| API health | <http://127.0.0.1:8000/health> |
| OpenAPI / Swagger | <http://127.0.0.1:8000/docs> |
| Dashboard | <http://127.0.0.1:8501> |
| Dashboard health | <http://127.0.0.1:8501/_stcore/health> |

### 3. Verify the API

Health check:

```powershell
Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/health" `
    -Method Get
```

Authenticated prediction:

```powershell
$apiKey = "<the API_KEY value from your .env file>"

$body = @{
    Type = "M"
    air_temperature = 300.0
    process_temperature = 310.0
    rotational_speed = 1500
    torque = 40.0
    tool_wear = 100
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/predict" `
    -Method Post `
    -Headers @{ "X-API-Key" = $apiKey } `
    -ContentType "application/json" `
    -Body $body
```

Response shape:

```json
{
  "failure_probability": 0.0,
  "prediction": 0,
  "risk_level": "low",
  "threshold": 0.6,
  "model_version": "1.0.0"
}
```

The exact probability depends on the supplied machine state. `POST /predict`
does **not** write to PostgreSQL automatically. The automation workflow records
accepted results through `POST /prediction-history`; this separation keeps
inference and persistence explicit.

### 4. Stop the stack

```powershell
docker compose down
```

The named PostgreSQL volume is retained. `docker compose down -v` also deletes
the stored database and must only be used when that data is intentionally
disposable.

> **Existing-volume warning:** Changing `POSTGRES_PASSWORD` in `.env` does not
> change the database role password already initialized inside an existing
> PostgreSQL volume. Update the role deliberately or recreate the volume only
> when its data can be discarded.

### Windows helper scripts

The repository also provides `start-system.ps1` and `stop-system.ps1`.
If PowerShell blocks local scripts, enable them only for the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
```

Then run:

```powershell
.\start-system.ps1
.\stop-system.ps1
```

## Developer environment

Docker is sufficient to run the application. Python is required for training,
benchmark generation and the automated test suite.

The accepted local environment uses Python 3.14 and the exact dependency
snapshot in `requirements-lock.txt`:

```powershell
py -3.14 -m venv .venv

Set-ExecutionPolicy `
    -Scope Process `
    -ExecutionPolicy Bypass `
    -Force

.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-lock.txt
python -m pytest -ra --tb=short --cache-clear
```

Component-specific runtime files are used by the Docker images:

- `requirements-api.txt`;
- `requirements-dashboard.txt`;
- `requirements-dev.txt` for local development and tests.

## Architecture

The core application is a three-service Docker Compose stack. n8n and the
Cloudflare Quick Tunnel are optional external demonstration components, not
hidden runtime dependencies of the local application.

```mermaid
flowchart LR
    CLIENT[Direct API client]

    subgraph OPTIONAL[Optional external automation]
        N8N[n8n workflow]
        TUNNEL[Cloudflare Quick Tunnel]
        EMAIL[Email provider]
    end

    subgraph COMPOSE[Docker Compose]
        API[FastAPI API<br/>saved Random Forest pipeline]
        DB[(PostgreSQL)]
        DASH[Streamlit dashboard]
        VOL[(postgres_data volume)]
    end

    CLIENT --> API
    N8N --> TUNNEL --> API
    N8N --> EMAIL
    API <--> DB
    DASH --> API
    VOL --- DB
```

| Component | Responsibility |
|---|---|
| FastAPI | Validation, inference, authentication and persistence endpoints |
| Saved model pipeline | Encoding, scaling and Random Forest probability |
| PostgreSQL | Prediction history and machine-specific alert state |
| Streamlit | Read-only monitoring through the API |
| n8n | Optional orchestration, risk routing, retries and notifications |
| Cloudflare Quick Tunnel | Temporary demo connectivity from n8n Cloud |

The full component, data-flow, trust-boundary and recovery description is in
[docs/architecture.md](docs/architecture.md).

## Runtime behavior

### Prediction path

1. A client sends six machine parameters to `POST /predict`.
2. Pydantic validates the schema and configured lower bounds.
3. The stored scikit-learn pipeline applies preprocessing and inference.
4. The API converts probability into a binary prediction and risk level.
5. The response includes the model version and active threshold.

The model input features are:

- product `Type` (`L`, `M` or `H`);
- air temperature;
- process temperature;
- rotational speed;
- torque;
- tool wear.

### Automation path

The optional n8n workflow:

1. calls `/predict`;
2. records the result through `/prediction-history`;
3. routes the response by risk level;
4. reads and updates alert state for HIGH and CRITICAL results;
5. sends a maintenance alert only when the 30-minute cooldown allows it;
6. sends a system-error notification if API retries are exhausted.

| Risk level | Demonstrator action |
|---|---|
| LOW | Log only |
| MEDIUM | Add to monitoring flow |
| HIGH | Maintenance warning subject to cooldown |
| CRITICAL | Immediate warning subject to cooldown |

The sanitized workflow export is available at
[`docs/n8n/predictive-maintenance_workflow-sanitized.json`](docs/n8n/predictive-maintenance_workflow-sanitized.json).
Credentials, recipient addresses and temporary endpoints must be configured
after import.

### Persistence and dashboard

PostgreSQL stores two application datasets:

| Table | Purpose |
|---|---|
| `prediction_history` | Timestamped model outputs and selected operating data |
| `alert_state` | Latest alert time, level and probability for each machine |

The dashboard never connects directly to PostgreSQL:

```text
PostgreSQL → FastAPI read endpoints → Streamlit dashboard
```

It retrieves prediction history and alert states, refreshes every 10 seconds,
and displays machine-level risk, probability history, distribution and records.

## API interface

Protected endpoints require the `X-API-Key` header. Health and service metadata
remain available for operational checks.

| Method | Endpoint | Authentication | Purpose |
|---|---|---|---|
| `GET` | `/` | No | Basic service status |
| `GET` | `/health` | No | Health check |
| `GET` | `/model-info` | No | Model metadata |
| `POST` | `/predict` | API key | Generate a prediction |
| `POST` | `/prediction-history` | API key | Store one prediction record |
| `GET` | `/prediction-history` | API key | Read recent prediction records |
| `GET` | `/alert-state/{machine_id}` | API key | Read one machine alert state |
| `PUT` | `/alert-state/{machine_id}` | API key | Insert or update alert state |
| `GET` | `/alert-states` | API key | Read all alert states |

Prediction request:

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

Prediction response:

```json
{
  "failure_probability": 0.72,
  "prediction": 1,
  "risk_level": "high",
  "threshold": 0.6,
  "model_version": "1.0.0"
}
```

Validation rejects missing fields, unsupported machine types and values outside
the current numeric bounds before model inference. Zero torque and zero tool
wear remain valid according to the current schema.

## Machine-learning model

### Dataset and pipeline

The AI4I 2020 dataset contains 10,000 synthetic observations and 339 machine
failures. The deployed scikit-learn pipeline combines:

- one-hot encoding for product type;
- standard scaling for numerical inputs;
- a class-balanced Random Forest classifier;
- deterministic training with `random_state=42`.

Model version `1.0.0` uses a binary decision threshold of `0.60`.

### Holdout evaluation

Evaluation on the stratified 20% test split:

| Metric | Result |
|---|---:|
| Precision | 0.7727 |
| Recall | 0.7500 |
| F1-score | 0.7612 |
| Average precision | 0.8231 |
| True positives | 51 |
| False positives | 15 |
| False negatives | 17 |
| True negatives | 1,917 |

These values describe performance on synthetic data, not expected production
performance in a real factory.

## Engineering benchmark

The repository compares the Random Forest with a transparent engineering
threshold under three controlled conditions. The purpose is to test when model
complexity adds value and when a rule or input-quality gate is more direct.

| Scenario | Engineering threshold | Random Forest 0.60 | Interpretation |
|---|---|---|---|
| Mixed-failure holdout | 44.1% recall, 19.2% precision, 126 false positives | 75.0% recall, 77.3% precision, 15 false positives | ML handled heterogeneous patterns better |
| Controlled slow HDF drift | Boundary detected in 20/20 runs | Alerted in 0/20 runs | The documented physical boundary was more direct |
| Isolated sensor noise | 60 false alerts | 0 false alerts | Validate signal quality before adding model complexity |

The slow-drift ground truth and engineering rule use the same documented
8.6 K boundary. That result demonstrates direct rule behavior; it is not
independent proof of preventive lead time or universal rule superiority.

### Operating-point trade-off

| Method | Recall | Precision | False positives | False negatives |
|---|---:|---:|---:|---:|
| Engineering threshold | 44.1% | 19.2% | 126 | 38 |
| Random Forest 0.40 | 79.4% | 55.1% | 44 | 14 |
| Random Forest 0.60 | 75.0% | 77.3% | 15 | 17 |
| Random Forest 0.80 | 64.7% | 89.8% | 5 | 24 |

The threshold is an operating decision. A real pilot must quantify the cost of
unnecessary inspections and missed failures before selecting it.

### Reproduce the benchmark

Run from the project root with the locked environment:

```powershell
python benchmarks\generate_scenarios.py

python benchmarks\evaluate_scenarios.py `
    --model-path models\random_forest_model.joblib `
    --model-source-label "repository model"

python -m pytest -q `
    tests\test_scenario_generator.py `
    tests\test_scenario_evaluator.py
```

Detailed assumptions, machine-readable outputs and limitations:

- [scenario design](benchmarks/scenario_design.md);
- [decision summary](benchmarks/results/decision_summary.md);
- [scenario metrics](benchmarks/results/scenario_metrics.csv);
- [next testable hypothesis](benchmarks/next_hypothesis.md).

This benchmark does not establish real scrap reduction, production ROI,
preventive lead time or industrial validity.

## Testing and reproducibility

Run the complete automated suite:

```powershell
python -m pytest -ra --tb=short --cache-clear
```

Accepted baseline:

```text
32 passed
```

Coverage includes:

- model loading, probability bounds, threshold and risk logic;
- schema validation and authenticated API behavior;
- agreement between direct and API inference;
- deterministic scenario generation and evaluation;
- in-memory pipeline retraining against the reference model.

Retrain the model and regenerate the training report:

```powershell
python -m src.train
```

Generated outputs:

```text
models/random_forest_model_retrained.joblib
models/training_report.json
```

The retrained model is a local verification artifact and is ignored by Git.
The automated reproducibility test retrains independently in memory rather
than comparing two stored copies of the same artifact.

`pytest.ini` filters one exact upstream deprecation warning emitted by
`joblib==1.5.3` under `numpy==2.5.1`. The filter is restricted to
`joblib.numpy_pickle` and must be reviewed when either dependency changes.

## Repository map

```text
benchmarks/            deterministic scenarios, evaluation and results
dashboard/             Streamlit monitoring application
data/                  attributed AI4I source dataset
db/                    PostgreSQL initialization
docs/                  architecture, case study, images and n8n export
models/                deployed model and training report
src/                   training, inference, API, schemas, auth and DB access
tests/                 model, API, reproducibility and benchmark tests
compose.yaml           local three-service orchestration
ACCEPTANCE_TEST.md      integrated technical acceptance checklist
```

Key documents:

- [System architecture](docs/architecture.md)
- [Technical case study](docs/case-study.md)
- [Acceptance test](ACCEPTANCE_TEST.md)
- [Benchmark decision summary](benchmarks/results/decision_summary.md)
- [Data and derived-artifact licensing](DATA_LICENSE.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)

## Security boundaries

Implemented controls:

- protected API operations require `X-API-Key`;
- secret comparison uses a constant-time comparison;
- real credentials remain in the ignored `.env` file;
- PostgreSQL is not published as a host-accessible service;
- the dashboard reads data through the API rather than direct SQL access;
- the public n8n export contains placeholders instead of credentials,
  recipients or temporary endpoints.

These controls are appropriate for a demonstrator, not a production security
architecture. The API key is a shared secret, local HTTP is not an enterprise
identity layer, and Cloudflare Quick Tunnel is temporary demo infrastructure.
A real deployment requires TLS ownership, managed secrets, identity and access
control, network policy, audit retention and cybersecurity review.

## Limitations

- The dataset is synthetic and contains no real factory operating history.
- No confirmed maintenance outcomes feed back into model evaluation.
- False-alert and missed-failure economics are unknown.
- LOW / MEDIUM / HIGH / CRITICAL bands are prototype rules, not standards.
- The model has no production drift or performance monitoring.
- The external tunnel is temporary and unsuitable as a production endpoint.
- The system is not safety-certified or validated for autonomous decisions.

A real pilot must begin with process understanding, data-quality and label
assessment, failure-cost definition, security design, threshold validation and
human ownership of maintenance decisions.

## Project status

The technical demonstrator has passed its defined acceptance baseline. The
next phase is not more cosmetic model tuning; it is external validation:

1. interview industrial users about the actual decision process;
2. audit accessible machine, quality and maintenance data;
3. define a narrow pilot and measurable business outcome;
4. validate on real operational data before making performance claims.

## Licensing

Original project code and documentation are available under the
[MIT License](LICENSE).

The AI4I dataset and dataset-derived artifacts require the attribution in
[DATA_LICENSE.md](DATA_LICENSE.md). Third-party dependencies remain under their
own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Disclaimer

This repository is an engineering and machine-learning demonstrator. It does
not claim to predict failures in real industrial equipment without further
domain-specific validation, operational risk analysis, secure integration,
monitoring and accountable human decision ownership.
