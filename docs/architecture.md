# System Architecture

## Overview

This project demonstrates an end-to-end machine-learning and automation
workflow for industrial failure-risk assessment.

The system is separated into five main layers:

1. machine/process input;
2. machine-learning inference;
3. automation and risk routing;
4. persistent storage;
5. monitoring and alerting.

---

## High-Level Architecture

```mermaid
flowchart TD

    A[Machine Operating Data] --> B[n8n Workflow]

    B --> C[Cloudflare Quick Tunnel]

    C --> D[FastAPI ML Service]

    D --> E[Input Validation]
    E --> F[Random Forest Pipeline]

    F --> G[Failure Probability]
    G --> H[Risk Classification]

    H --> I[LOW]
    H --> J[MEDIUM]
    H --> K[HIGH]
    H --> L[CRITICAL]

    G --> M[Prediction History API]
    M --> N[(PostgreSQL)]

    K --> O[Read Alert State]
    L --> O

    O --> P{30-minute cooldown expired?}

    P -->|Yes| Q[Send Maintenance Alert]
    P -->|No| R[Suppress Duplicate Alert]

    Q --> S[Update Alert State]
    S --> N

    N --> T[FastAPI Read Endpoints]
    T --> U[Streamlit Dashboard]

    D -. API unavailable .-> V[Retry]
    V -. retries exhausted .-> W[System Error Alert]
```

---

## Docker Architecture

```mermaid
flowchart LR

    subgraph Docker Compose
        API[FastAPI API]
        DB[(PostgreSQL)]
        DASH[Streamlit Dashboard]
    end

    DB -->|healthy| API
    API -->|healthy| DASH

    API --> DB
    DASH --> API

    VOL[(postgres_data volume)] --> DB
```

---

## Prediction Flow

```text
Machine parameters
        ↓
Pydantic validation
        ↓
Saved preprocessing pipeline
        ↓
Random Forest classifier
        ↓
Failure probability
        ↓
Risk classification
        ↓
Structured API response
```

The inference service returns:

- failure probability;
- binary prediction;
- risk level;
- decision threshold;
- model version.

---

## Automation Flow

n8n receives or generates machine-state input and calls the FastAPI
prediction endpoint.

The response is routed according to risk level.

### LOW

```text
Prediction
→ log result
→ no alert
```

### MEDIUM

```text
Prediction
→ log result
→ monitoring action
```

### HIGH / CRITICAL

```text
Prediction
→ query machine alert state
→ evaluate 30-minute cooldown
→ send maintenance email if allowed
→ update persisted alert state
```

---

## Failure Handling

The ML API request uses retry logic.

If the API remains unavailable after retry attempts:

```text
API request failure
        ↓
error output
        ↓
System Error Context
        ↓
system notification
        ↓
workflow stopped with error
```

This prevents an API failure from being interpreted as a valid prediction.

---

## Persistence

PostgreSQL contains two primary logical datasets.

### prediction_history

Stores the audit trail for model inference:

- timestamp;
- machine ID;
- failure probability;
- risk level;
- prediction;
- threshold;
- relevant operating parameters;
- model version.

### alert_state

Stores the latest alert state for each machine:

- machine ID;
- last alert timestamp;
- last risk level;
- last probability.

The alert state enables cooldown behavior across independent workflow
executions.

---

## Dashboard Data Flow

The Streamlit dashboard does not connect directly to PostgreSQL.

```text
PostgreSQL
    ↓
FastAPI read endpoints
    ↓
Streamlit dashboard
```

The dashboard currently retrieves:

```text
GET /prediction-history
GET /alert-states
```

and refreshes automatically every 10 seconds.

---

## External Connectivity

During development and demonstration:

```text
n8n Cloud
    ↓
Cloudflare Quick Tunnel
    ↓
local FastAPI container
```

Cloudflare Quick Tunnel provides temporary connectivity only.

It is not treated as the production deployment architecture.

---

## Security Boundaries

Protected API operations require:

```text
X-API-Key
```

Secrets are supplied through environment variables.

The real `.env` file is excluded from version control.

PostgreSQL is kept inside the Docker network rather than being exposed as a
public application service.

---

## Scope

This architecture demonstrates system integration around an ML model.

It does not represent:

- a production-certified maintenance system;
- a safety-critical control system;
- a validated real-factory predictive-maintenance deployment.

The current dataset is synthetic and real industrial deployment would require
new validation, security design, monitoring, and operational ownership.

## System View

![n8n workflow](images/n8n-workflow.png)

The automation layer routes prediction results into different operational
actions and handles high-risk alerts, cooldown state and API failure.

![Monitoring dashboard](images/dashboard_overview.png)

The monitoring interface displays machine-specific prediction and alert
history.

![FastAPI interface](images/swagger-api.png)

FastAPI provides the interface between the ML pipeline, automation layer and
persistent data services.
