# System Architecture

## Purpose and scope

This document describes the implemented architecture of the industrial
predictive-maintenance demonstrator. It separates the self-contained local
application from the optional external automation used during demonstrations.

The architecture is designed to prove an integration pattern:

```text
validated operating data
    → explicit decision service
    → automation and persistence
    → observable technical action
```

It is not a production-certified maintenance architecture or a safety-critical
control system.

## Architecture principles

The implementation follows five practical boundaries:

1. **Inference is explicit.** `POST /predict` returns a decision but does not
   silently persist it.
2. **Persistence stays behind the API.** Neither the dashboard nor n8n connects
   directly to PostgreSQL.
3. **Automation is optional.** The Docker stack can run and serve predictions
   without n8n or an external tunnel.
4. **State survives workflow executions.** Prediction history and alert
   cooldown state are stored in PostgreSQL.
5. **Demonstrator claims remain bounded.** Health checks, API-key protection
   and test coverage are not presented as production observability or security.

## System context

```mermaid
flowchart LR
    USER[Direct API client]

    subgraph EXTERNAL[Optional external demonstration services]
        N8N[n8n workflow]
        TUNNEL[Cloudflare Quick Tunnel]
        MAIL[Email provider]
    end

    subgraph HOST[Local Docker host]
        subgraph COMPOSE[Docker Compose network]
            API[FastAPI API<br/>saved Random Forest pipeline]
            DB[(PostgreSQL)]
            DASH[Streamlit dashboard]
            VOL[(postgres_data volume)]
        end
    end

    USER -->|HTTP + X-API-Key| API
    N8N -->|HTTPS| TUNNEL
    TUNNEL -->|forward to host port 8000| API
    N8N -->|notification| MAIL
    API <--> DB
    DASH -->|internal HTTP| API
    VOL --- DB
```

### Core and optional components

| Component | Runtime location | Required for local stack | Responsibility |
|---|---|---:|---|
| FastAPI | `api` container | Yes | Validation, inference, authentication and data endpoints |
| Random Forest pipeline | Inside `api` image | Yes | Preprocessing and failure probability |
| PostgreSQL | `db` container | Yes | Prediction history and alert state |
| Streamlit | `dashboard` container | Yes | Monitoring through API read endpoints |
| n8n | External cloud or separate host | No | Orchestration, routing, retries and notifications |
| Cloudflare Quick Tunnel | Host process | No | Temporary access from n8n Cloud to the local API |
| Email provider | External | No | HIGH, CRITICAL and system-error notifications |

### Network exposure

| Interface | Exposure |
|---|---|
| FastAPI | Published on host port `8000` |
| Streamlit | Published on host port `8501` |
| PostgreSQL | Internal Compose network only |
| n8n | External to the supplied Compose stack |

The dashboard addresses the API through the internal Docker network. The
database is not published as a host-accessible application service.

## Core Docker architecture

```mermaid
flowchart LR
    subgraph COMPOSE[Docker Compose]
        DB[(db<br/>PostgreSQL)]
        API[api<br/>FastAPI + model]
        DASH[dashboard<br/>Streamlit]
    end

    DB -->|startup health dependency| API
    API -->|startup health dependency| DASH

    API -->|SQL through psycopg| DB
    DASH -->|HTTP read endpoints| API

    VOL[(postgres_data)] --- DB
```

The startup order is health-aware:

```text
PostgreSQL container healthy
    → API container starts and becomes healthy
    → dashboard container starts
```

This ordering reduces cold-start races. It does not provide runtime failover,
automatic database credential repair or production orchestration.

## Prediction flow

### Request path

```mermaid
sequenceDiagram
    participant C as Client or n8n
    participant A as FastAPI
    participant P as Pydantic schema
    participant M as Saved ML pipeline

    C->>A: POST /predict + X-API-Key
    A->>P: Validate schema and configured bounds
    alt Invalid request
        P-->>C: 422 validation response
    else Valid request
        P->>M: Six model features
        M-->>A: Failure probability
        A->>A: Apply threshold and risk bands
        A-->>C: Probability, prediction, risk, threshold, version
    end
```

The six inputs are:

- product `Type`;
- air temperature;
- process temperature;
- rotational speed;
- torque;
- tool wear.

The saved scikit-learn pipeline performs one-hot encoding, numerical scaling
and Random Forest inference. The API then applies:

```text
binary prediction = failure_probability >= 0.60
```

and maps probability to the demonstrator risk bands:

| Probability | Risk level |
|---:|---|
| `< 0.30` | LOW |
| `0.30 – < 0.60` | MEDIUM |
| `0.60 – < 0.80` | HIGH |
| `>= 0.80` | CRITICAL |

These bands are application rules, not validated maintenance standards.

### Inference and persistence are separate

`POST /predict` does not write to the database. A caller that needs an audit
record must explicitly send the accepted result to `POST /prediction-history`.

```mermaid
sequenceDiagram
    participant N as n8n or client
    participant A as FastAPI
    participant D as PostgreSQL

    N->>A: POST /predict
    A-->>N: Prediction response
    N->>A: POST /prediction-history
    A->>D: INSERT prediction_history
    D-->>A: Commit
    A-->>N: 201 logged
```

This separation allows stateless prediction calls, but it also means a caller
can receive a prediction without creating an audit record. Production use
would need an explicit policy for atomicity, delivery guarantees and retries.

## API surface

| Method | Endpoint | API key | Responsibility |
|---|---|---:|---|
| `GET` | `/` | No | Basic service status |
| `GET` | `/health` | No | API process health |
| `GET` | `/model-info` | No | Model name, version and threshold |
| `POST` | `/predict` | Yes | Validate and infer |
| `POST` | `/prediction-history` | Yes | Persist one prediction record |
| `GET` | `/prediction-history` | Yes | Return recent prediction records |
| `GET` | `/alert-state/{machine_id}` | Yes | Return one machine alert state |
| `PUT` | `/alert-state/{machine_id}` | Yes | Upsert machine alert state |
| `GET` | `/alert-states` | Yes | Return all alert states |

Authentication uses the `X-API-Key` header. The OpenAPI schema documents the
protected operations and request/response models.

## Automation flow

The supplied n8n export uses controlled machine input and orchestrates several
API calls. n8n is not bundled into `compose.yaml`.

```mermaid
flowchart TD
    INPUT[Machine input] --> PREDICT[POST /predict]
    PREDICT --> LOG[POST /prediction-history]
    LOG --> SWITCH{Risk level}

    SWITCH -->|LOW| LOW[Log only]
    SWITCH -->|MEDIUM| MEDIUM[Monitoring action]
    SWITCH -->|HIGH| STATE[GET alert state]
    SWITCH -->|CRITICAL| STATE

    STATE --> COOLDOWN{30-minute cooldown expired?}
    COOLDOWN -->|No| SUPPRESS[Suppress duplicate notification]
    COOLDOWN -->|Yes| ALERT[Send maintenance email]
    ALERT --> UPDATE[PUT alert state]

    PREDICT -. retries exhausted .-> ERROR[System-error notification]
    ERROR --> STOP[Stop workflow with error]
```

### Risk routing

| Risk | Workflow action | Email |
|---|---|---:|
| LOW | Store result | No |
| MEDIUM | Store and mark for monitoring | No immediate alert |
| HIGH | Evaluate cooldown and create maintenance warning | Conditional |
| CRITICAL | Evaluate cooldown and create immediate warning | Conditional |

### Alert cooldown

The workflow queries persisted state before sending HIGH or CRITICAL alerts:

```text
alert allowed when
    no previous machine alert exists
    OR current_time - last_alert_time >= 30 minutes
```

After a successful alert branch, n8n updates the state through the API. Because
the state is in PostgreSQL, it survives independent workflow executions and
normal container restarts.

The current design stores one latest state per machine. It is not a complete
notification-delivery ledger and does not prove that an email was received or
acted upon.

### API failure path

The prediction request uses retry behavior. When retries are exhausted, n8n
routes the execution to a system-error notification and stops the workflow.
The missing prediction is not interpreted as a healthy or low-risk result.

The sanitized workflow is stored at
[`n8n/predictive-maintenance_workflow-sanitized.json`](n8n/predictive-maintenance_workflow-sanitized.json).
Recipient addresses, credentials and temporary endpoints are placeholders.

## Persistence

PostgreSQL initialization is defined in `db/init.sql`. Application access is
implemented in `src/db.py` with psycopg.

### `prediction_history`

Purpose: immutable-style audit history of stored model results.

Stored fields include:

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

Not every model input is currently stored. The table is sufficient for the
demonstrator dashboard but is not a complete feature-level production audit.

### `alert_state`

Purpose: latest cooldown state for each machine.

Stored fields include:

- machine ID as primary key;
- last alert timestamp;
- last risk level;
- last probability.

The API uses an SQL upsert so each machine has one current state.

### Volume behavior

The `postgres_data` named volume survives:

```text
container restart
docker compose down
docker compose up
```

It is deleted by `docker compose down -v`.

PostgreSQL initialization variables are only applied when a new data directory
is created. Changing `POSTGRES_PASSWORD` in `.env` does not update the role
inside an existing volume. This was explicitly encountered during end-to-end
testing and must be handled as a credential migration, not mistaken for an API
or model failure.

## Dashboard data flow

```mermaid
sequenceDiagram
    participant S as Streamlit dashboard
    participant A as FastAPI
    participant D as PostgreSQL

    loop Every 10 seconds
        S->>A: GET /prediction-history?limit=1000
        A->>D: SELECT recent records
        D-->>A: Prediction rows
        A-->>S: JSON records

        S->>A: GET /alert-states
        A->>D: SELECT alert states
        D-->>A: Alert rows
        A-->>S: JSON records
    end
```

The dashboard presents:

- machine selection;
- current risk and latest probability;
- binary prediction;
- alert state;
- probability history;
- risk distribution;
- prediction-history records.

The dashboard is a monitoring client. It does not train the model, make direct
SQL calls or own alert state.

## Health and startup semantics

The Compose stack uses health checks to control startup order, but each health
signal has a limited meaning:

| Health signal | What it proves | What it does not prove |
|---|---|---|
| PostgreSQL health | Database process is accepting checks | Application credentials and every query work |
| FastAPI `/health` | API process responds | PostgreSQL authentication and persistence work |
| Streamlit health | Dashboard process responds | Downstream API and database calls succeed |

This distinction matters. A healthy API can still return `500` from a
database-backed endpoint if credentials or connectivity are wrong. The
end-to-end smoke test therefore verifies prediction, persistence, readback and
dashboard rendering in addition to container health.

## Failure and recovery behavior

| Failure | Current behavior | Recovery boundary |
|---|---|---|
| Invalid prediction input | FastAPI returns validation error before inference | Caller corrects request |
| Missing or wrong API key | Protected operation is rejected | Caller supplies configured key |
| Prediction API unavailable to n8n | Retries, then system-error branch | Restore endpoint and rerun deliberately |
| PostgreSQL unavailable | Pure `/predict` may work; persistence/read endpoints fail | Restore database connectivity |
| Stale database password in retained volume | Database-backed endpoints fail authentication | Migrate role password or intentionally recreate volume |
| Dashboard unavailable | API and database can continue | Restart dashboard container |
| Container restart | Named-volume records remain | Compose health ordering restarts clients |

The system does not currently provide a message queue, dead-letter queue,
multi-node failover, transactional outbox or automatic replay of failed writes.

## Trust and security boundaries

### Implemented controls

- Protected operations require a shared API key.
- API-key comparison uses a constant-time comparison.
- Secrets are supplied through environment variables.
- `.env` is excluded from Git and Docker build context.
- PostgreSQL is isolated from host port publication.
- The dashboard uses the API instead of database credentials.
- The public n8n export is sanitized.

### Demonstrator limitations

- A shared API key is not user identity, authorization or key rotation.
- Local host access uses HTTP unless an external TLS layer is added.
- Cloudflare Quick Tunnel is temporary and not an owned production endpoint.
- There is no rate limiting, centralized audit service or security monitoring.
- Email delivery depends on separately configured external credentials.
- Docker Compose is a single-host deployment, not a high-availability platform.

A production design would require managed secrets, owned TLS termination,
identity and role-based access, network policy, rate limits, vulnerability and
dependency management, centralized logging, backup/restore policy and formal
cybersecurity review.

## Verification and observability

Current operational evidence includes:

- container health states through `docker compose ps`;
- service logs through `docker compose logs`;
- API and dashboard health endpoints;
- PostgreSQL-backed history shown in the dashboard;
- 31 automated model, API, reproducibility and benchmark tests;
- an integrated acceptance checklist in
  [`../ACCEPTANCE_TEST.md`](../ACCEPTANCE_TEST.md).

This is adequate for a technical demonstrator. It is not production telemetry:
there are no centralized metrics, traces, service-level objectives, model-drift
alerts or long-term outcome monitoring.

## Production adaptation gaps

Before a real pilot or deployment, the architecture would need at least:

1. real process and maintenance data with governed labels;
2. explicit ownership of false alerts and missed failures;
3. production identity, authorization, secrets and network design;
4. durable event delivery and idempotent persistence policy;
5. database backup, restore, migration and retention procedures;
6. model, feature, service and business-outcome monitoring;
7. threshold validation against maintenance economics;
8. controlled rollout with human decision ownership;
9. documented rollback and incident response;
10. domain and safety review appropriate to the equipment.

## System views

### n8n workflow

![n8n workflow](images/n8n-workflow.png)

The optional automation layer routes prediction results, handles retries and
maintains the HIGH/CRITICAL cooldown state through API calls.

### Monitoring dashboard

![Predictive-maintenance dashboard showing a controlled risk progression](images/dashboard_overview.png)

The dashboard reads persisted records through FastAPI and displays
machine-specific prediction and alert history. The screenshot uses controlled,
model-derived demonstration records spanning all four risk bands; it does not
show production telemetry.

### FastAPI interface

![FastAPI interface](images/swagger-api.png)

OpenAPI exposes the service contract, validation schemas and protected
operations.

### Docker services

![Docker Compose runtime panel showing healthy API, dashboard and database services](images/docker-services.png)

The core application runs as three health-aware Compose services on one host.
The screenshot records a local runtime check in which all three services report
healthy.
