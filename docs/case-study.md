# Case Study – Industrial Predictive Maintenance ML & Automation Demonstrator

## Project Highlights

### End-to-end system

The project goes beyond model training and connects ML inference with
automation, persistent storage, alert handling and monitoring.

### Reliability-oriented design

The workflow includes API authentication, input validation, retry behavior,
persistent alert cooldown, database persistence and deliberate failure tests.

### Reproducible ML

The selected model can be recreated from code and an automated test verifies
that the retrained pipeline reproduces the stored model's prediction
probabilities.

## Executive Summary

This project demonstrates how a machine-learning model can be integrated into
a complete operational workflow for industrial failure-risk assessment.

The objective was deliberately broader than building a classifier in a
notebook.

The completed demonstrator connects:

```text
machine operating data
→ machine-learning inference
→ REST API
→ workflow automation
→ risk-based actions
→ persistent SQL storage
→ alert management
→ monitoring dashboard
```

The system uses the synthetic AI4I 2020 Predictive Maintenance dataset and is
intended as an engineering demonstrator rather than a validated production
predictive-maintenance product.

The final system includes:

- a reproducible Random Forest training pipeline;
- saved and versioned model inference;
- FastAPI prediction service;
- API-key authentication;
- Pydantic input validation;
- n8n automation;
- LOW / MEDIUM / HIGH / CRITICAL routing;
- persisted alert cooldown;
- automated email notifications;
- PostgreSQL prediction history;
- PostgreSQL machine alert state;
- Streamlit dashboard;
- Docker Compose orchestration;
- automated tests;
- failure and recovery acceptance testing.

---

# 1. Problem

Machine-learning projects often end after model evaluation.

A model may produce a useful probability, but in an operational environment
that probability alone has limited value.

A usable technical workflow also needs to answer questions such as:

- How does another system call the model?
- How are invalid inputs rejected?
- What happens after a high-risk prediction?
- How are repeated alerts prevented?
- Where are predictions stored?
- Can previous alerts be audited?
- What happens if the ML API is unavailable?
- How can operators inspect recent machine states?
- Can the application be restarted without losing data?

The purpose of this project was to build a prototype that addresses the
complete path between:

```text
model prediction
```

and:

```text
operational action
```

---

# 2. Dataset

The demonstrator uses the public:

**AI4I 2020 Predictive Maintenance Dataset**

Dataset characteristics:

```text
Observations:       10,000
Machine failures:     339
Failure rate:        3.39%
```

The target is strongly imbalanced.

This means accuracy alone would provide a misleading view of model quality.

A classifier predicting almost every observation as healthy could achieve
high overall accuracy while failing to detect the events that matter.

For this reason, model development focused more heavily on:

- failure precision;
- failure recall;
- F1-score;
- Average Precision;
- false positives;
- false negatives.

---

# 3. Leakage Prevention

Several columns in the original dataset describe specific failure mechanisms.

Using those columns as model inputs would reveal information closely related
to the target and create unrealistic performance.

The deployed model therefore uses only:

```text
Type
Air temperature [K]
Process temperature [K]
Rotational speed [rpm]
Torque [Nm]
Tool wear [min]
```

Identifier columns and explicit failure indicators were excluded.

This was an important design decision because the objective was not to achieve
the highest possible score, but to create a more defensible prediction
pipeline.

---

# 4. Model Development

Several classical machine-learning approaches were investigated during the
development process, including:

- Logistic Regression;
- Decision Tree;
- Random Forest.

The final demonstrator uses a Random Forest classifier.

The model is stored together with preprocessing in a scikit-learn Pipeline.

Categorical preprocessing:

```text
Type
→ OneHotEncoder
```

Numerical preprocessing:

```text
temperature
speed
torque
tool wear
→ StandardScaler
```

This allows the same preprocessing operations used during training to be
applied automatically during inference.

---

# 5. Final Model

Model version:

```text
1.0.0
```

Random Forest configuration:

```text
n_estimators       = 200
max_depth          = None
min_samples_split  = 10
min_samples_leaf   = 5
max_features       = None
class_weight       = balanced_subsample
random_state       = 42
```

Training configuration:

```text
80% training
20% testing
stratified split
random_state = 42
```

Binary decision threshold:

```text
0.60
```

---

# 6. Model Results

Evaluation at threshold `0.60` produced:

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

In practical terms, on this synthetic test split:

```text
51 failures were detected
17 failures were missed
15 false alarms were generated
1917 normal cases were correctly classified
```

The model therefore represents a compromise between detecting failures and
avoiding excessive false alarms.

These results must not be interpreted as expected performance in a real
factory because the underlying dataset is synthetic.

---

# 7. Risk Classification

The model probability is converted into four operational risk categories.

| Probability | Risk |
|---|---|
| `< 0.30` | LOW |
| `0.30 – < 0.60` | MEDIUM |
| `0.60 – < 0.80` | HIGH |
| `>= 0.80` | CRITICAL |

The binary failure threshold is `0.60`.

The four risk bands serve as demonstrator workflow rules and are not validated
industrial maintenance thresholds.

They allow the automation layer to demonstrate different operational
responses depending on model output.

---

# 8. Moving the Model Out of the Notebook

A central project milestone was moving the model from exploratory development
into reusable application code.

The project separates:

```text
training
inference
configuration
validation
authentication
database access
API logic
```

into dedicated Python modules.

This means inference does not depend on manually running notebook cells.

A saved model can be loaded directly by the application and called through a
standard Python function.

---

# 9. FastAPI Prediction Service

The inference logic is exposed using FastAPI.

Example request:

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

Example response structure:

```json
{
  "failure_probability": 0.72,
  "prediction": 1,
  "risk_level": "high",
  "threshold": 0.6,
  "model_version": "1.0.0"
}
```

The API makes the model available to external systems without requiring them
to know anything about scikit-learn or the model implementation.

---

# 10. Input Validation

Industrial automation should not silently accept obviously invalid input.

Pydantic schemas therefore validate incoming machine parameters.

Examples:

```text
Type must be L, M or H
rotational_speed > 0
air_temperature > 0
process_temperature > 0
torque >= 0
tool_wear >= 0
```

Invalid requests return validation errors before reaching model inference.

This behavior is also covered by automated API tests.

---

# 11. API Authentication

Prediction and data-management endpoints are protected using an API key.

The client sends:

```text
X-API-Key
```

The key is loaded from an environment variable rather than stored in source
code.

Tests verify that:

```text
missing API key → rejected
wrong API key   → rejected
valid API key   → request accepted
```

---

# 12. Automation with n8n

The next stage of the project connected the ML API with n8n.

The core workflow is:

```text
machine input
↓
FastAPI prediction
↓
prediction logging
↓
risk switch
├── LOW
├── MEDIUM
├── HIGH
└── CRITICAL
```

The objective was to show that the ML result can automatically change what
the surrounding system does.

---

# 13. Operational Actions

## LOW

```text
Action:
Log only

Priority:
none
```

No immediate alert is generated.

---

## MEDIUM

```text
Action:
Add to monitoring list

Priority:
normal
```

The machine state is treated as something that should be monitored but does
not require immediate intervention.

---

## HIGH

```text
Action:
Create maintenance warning

Priority:
high
```

The workflow checks previous machine alert state before sending a new email.

---

## CRITICAL

```text
Action:
Immediate maintenance warning

Priority:
critical
```

The critical path uses the same persisted cooldown mechanism while
representing the highest workflow priority.

---

# 14. Preventing Alert Spam

A naive automation would send a new email every time a high-risk machine is
evaluated.

If measurements arrived frequently, this could generate repeated
notifications for the same unresolved condition.

To prevent this, the system stores:

```text
machine_id
last_alert_time
last_risk_level
last_probability
```

in PostgreSQL.

Before sending a HIGH or CRITICAL notification:

```text
read alert state
↓
check last_alert_time
↓
30 minutes elapsed?
├── YES → send email
└── NO  → suppress duplicate alert
```

After an alert is sent, the persisted machine alert state is updated.

This makes the cooldown persistent across independent n8n executions.

---

# 15. Persistent Prediction History

Every successful prediction can be written to PostgreSQL.

The prediction history contains:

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

This provides an audit trail instead of treating each prediction as a
temporary event.

It also supplies data for the monitoring dashboard.

---

# 16. Failure Handling

A technical workflow must also define what happens when the ML service itself
fails.

The n8n API call therefore includes retry behavior.

Failure path:

```text
prediction API unavailable
↓
retry
↓
still unavailable
↓
error output
↓
System Error Context
↓
system-error notification
↓
Stop and Error
```

This is important because:

```text
API unavailable
```

must not accidentally become:

```text
machine is healthy
```

The system explicitly distinguishes between a model result and a system
failure.

---

# 17. Monitoring Dashboard

A Streamlit dashboard provides a simple operational view of stored data.

The dashboard supports:

- machine selection;
- current risk;
- failure probability;
- binary prediction;
- last alert state;
- last alert probability;
- last alert timestamp;
- failure-probability history;
- risk distribution;
- prediction-history table;
- model version.

Data flow:

```text
PostgreSQL
↓
FastAPI
↓
Streamlit
```

The dashboard intentionally does not connect directly to the database.

It refreshes automatically every:

```text
10 seconds
```

---

# 18. Containerization

The application is containerized using Docker.

The main Docker Compose services are:

```text
api
dashboard
db
```

Startup dependencies are health-aware:

```text
PostgreSQL healthy
↓
FastAPI starts
↓
FastAPI healthy
↓
Dashboard starts
```

PostgreSQL uses a named Docker volume so data survives normal container
shutdown and restart.

---

# 19. Testing Strategy

The project combines automated tests with manual system-level acceptance
tests.

Current automated suite:

```text
21 tests
21 passed
```

Automated tests cover areas including:

- model loading;
- deterministic inference;
- threshold behavior;
- risk classification;
- API health;
- model metadata;
- valid inference;
- invalid machine types;
- invalid physical values;
- missing inputs;
- API authentication;
- direct-model vs API consistency;
- model reproducibility.

---

# 20. End-to-End Acceptance Testing

The full technical system was also deliberately tested as an integrated
workflow.

Verified cases include:

```text
FastAPI healthy
Streamlit healthy
PostgreSQL healthy

LOW routing
MEDIUM routing
HIGH routing
CRITICAL routing

HIGH cooldown
CRITICAL cooldown

prediction logging
alert-state persistence
dashboard refresh

invalid API key
invalid machine input

ML API unavailable
system-error notification
API recovery

database shutdown
database recovery

Docker Compose cold start
data persistence
```

The final technical acceptance status is:

```text
PASS
```

---

# 21. Reproducibility

A separate training script can recreate the selected Random Forest pipeline.

The retrained model is compared against the saved reference model on the same
test split.

The resulting prediction probabilities were verified to be numerically
equivalent.

This reduces dependence on an undocumented notebook state and demonstrates
that the saved model can be reconstructed from code.

---

# 22. Key Engineering Decisions

Several decisions significantly shaped the final demonstrator.

## Avoiding target leakage

Failure mechanism indicators were excluded even though including them could
have produced stronger apparent model performance.

The objective was a more defensible pipeline rather than the highest possible
score.

---

## Prioritizing the complete system

Instead of spending the entire project optimizing ML metrics, development
continued into:

```text
API
automation
database
alerting
dashboard
deployment
testing
```

This reflects how model value is often created through integration rather
than through the model alone.

---

## PostgreSQL instead of temporary workflow storage

Initial workflow prototypes used n8n Data Tables.

The final architecture moved prediction history and alert-state persistence
to PostgreSQL.

This created a clearer application boundary and allowed both the API and
dashboard to work against the same persistent data layer.

---

## API layer between dashboard and database

The Streamlit dashboard reads data through FastAPI instead of directly
querying PostgreSQL.

This keeps the database behind an application interface and avoids coupling
the UI directly to database implementation details.

---

## Persistent cooldown instead of execution-local cooldown

Alert timestamps are stored in PostgreSQL.

This means duplicate-alert prevention does not depend only on one workflow
execution remaining alive.

---

## Failure is treated differently from low risk

An unavailable ML API results in an error workflow.

It is never interpreted as a normal or low-risk machine state.

---

# 23. What Worked Well

The strongest part of the project is the integration between components.

The demonstrator proves that a prediction can move through:

```text
validated machine data
→ ML model
→ API
→ automation
→ SQL persistence
→ risk-dependent action
→ alert management
→ dashboard
```

The project also moved from exploratory notebook work toward reproducible
application code and explicit failure handling.

---

# 24. What Would Need Improvement for Production

The current demonstrator should not be deployed directly into a real factory.

A production system would require significant additional engineering.

Important areas include:

- real machine and maintenance data;
- reliable labels for confirmed failures;
- plant-specific feature engineering;
- production network architecture;
- secure authentication and authorization;
- stable deployment infrastructure;
- TLS and secrets management;
- observability;
- logging and metrics;
- service-level monitoring;
- data-quality monitoring;
- model-drift detection;
- versioned model deployment;
- rollback strategy;
- backup and disaster recovery;
- validated alert thresholds;
- maintenance-process integration;
- human ownership of decisions.

---

# 25. Main Limitation – Synthetic Dataset

The most important limitation is the dataset.

AI4I 2020 is synthetic.

Therefore the project demonstrates:

```text
technical architecture
ML workflow
system integration
automation logic
```

but does not demonstrate:

```text
validated predictive-maintenance value in a real factory
```

This distinction is deliberately maintained throughout the project
documentation.

---

# 26. Threshold Limitation

The current system uses:

```text
binary threshold = 0.60
```

and prototype risk bands.

A real customer pilot would need to estimate the business consequences of:

```text
false positive
```

versus:

```text
false negative
```

For example:

```text
unnecessary maintenance cost
vs.
unplanned machine downtime
```

The threshold should then be selected using real operational costs rather than
only model metrics.

---

# 27. Missing Feedback Loop

The prototype stores predictions but does not currently receive confirmed
real-world outcomes such as:

```text
failure actually occurred
maintenance performed
part replaced
false alert confirmed
```

A real deployment would need this feedback loop.

Without it, long-term production precision and recall cannot be measured.

---

# 28. No Model Drift Monitoring

The current system does not continuously monitor changes in:

- input distributions;
- failure probability distributions;
- failure rate;
- prediction quality.

A production solution would require drift detection and an explicit model
retraining policy.

---

# 29. External Connectivity Limitation

During development, n8n Cloud reaches the local API through Cloudflare Quick
Tunnel.

This is convenient for demonstration but intentionally temporary.

The tunnel hostname can change and the setup does not represent the final
production architecture.

---

# 30. How This Could Become a Real Customer Pilot

The next step should not be selling the existing model as a finished
predictive-maintenance product.

A more realistic commercial entry point is a limited:

# ML & Automation Feasibility Pilot

A pilot could follow this process.

## Step 1 – Process discovery

Understand:

- what operational decision is currently manual;
- who makes that decision;
- what data they use;
- how often the decision occurs;
- what happens when the decision is wrong.

---

## Step 2 – Data audit

Investigate:

- available machine/process data;
- history length;
- sampling frequency;
- missing values;
- sensor reliability;
- labels;
- maintenance records;
- failure definitions.

---

## Step 3 – Baseline

Build a transparent baseline.

The objective is first to answer:

```text
Does the available data contain useful predictive signal?
```

rather than immediately deploying a complex model.

---

## Step 4 – Automation prototype

Connect model or decision logic to one limited operational workflow.

For example:

```text
new data
↓
risk assessment
↓
automatic classification
↓
operator notification
↓
audit trail
```

---

## Step 5 – Controlled validation

Compare predictions and automated actions with actual operational outcomes.

Measure:

- useful detections;
- false alerts;
- missed events;
- time saved;
- operational response;
- maintenance impact.

---

## Step 6 – Go / No-Go decision

At the end of the pilot, decide whether:

```text
the system creates enough measurable value
```

to justify a production implementation.

---

# 31. Broader Applications

Although this demonstrator uses predictive maintenance as the example, the
architecture is reusable.

Possible industrial applications include:

- quality-risk prediction;
- process anomaly prioritization;
- abnormal cycle-time detection;
- maintenance prioritization;
- automated quality reporting;
- service-case prioritization;
- production exception handling;
- inventory-risk detection;
- order-risk classification.

The reusable architecture is:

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
business or technical action
↓
monitoring
```

---

# 32. Main Learning

The most important result of the project is not the Random Forest itself.

The project demonstrates the transition from:

```text
"I have a model."
```

to:

```text
"I have a system that can use a model."
```

In many practical applications, that integration layer determines whether a
machine-learning result can create operational value.

---

# 33. Current Project Status

Technical development:

```text
COMPLETE
```

Technical acceptance:

```text
PASS
```

Automated tests:

```text
21 / 21 passed
```

Current phase:

```text
portfolio and B2B packaging
```

The system remains a technical demonstrator based on synthetic data and is
not presented as a production predictive-maintenance deployment.