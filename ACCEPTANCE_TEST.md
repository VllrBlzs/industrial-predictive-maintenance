# Technical Acceptance Test

Status: PASS

## Core system

- [x] FastAPI healthy
- [x] Streamlit healthy
- [x] PostgreSQL healthy
- [x] Docker Compose cold start
- [x] PostgreSQL persistence

## API

- [x] Valid prediction
- [x] API key authentication
- [x] Invalid API key rejected
- [x] Invalid machine input rejected
- [x] Automated test suite passes

## Automation

- [x] LOW routing
- [x] MEDIUM routing
- [x] HIGH routing
- [x] CRITICAL routing
- [x] HIGH cooldown
- [x] CRITICAL cooldown
- [x] System error handling
- [x] System error email

## Data

- [x] Prediction history stored in PostgreSQL
- [x] Alert state stored in PostgreSQL
- [x] Data survives container restart

## Dashboard

- [x] PostgreSQL-backed data
- [x] Machine selector
- [x] Current risk
- [x] Failure probability
- [x] Alert state
- [x] History chart
- [x] Automatic refresh

## Limitations

- AI4I 2020 is a synthetic dataset.
- This is a technical demonstrator, not a validated production predictive-maintenance system.
- Cloudflare Quick Tunnel is currently used for development/demo connectivity.