# AI Workflow Orchestrator

Production-style FastAPI backend for submitting, executing, observing, and auditing asynchronous AI workflow jobs.

This project is intentionally backend-first. It demonstrates API architecture, async job orchestration, PostgreSQL persistence, Redis-backed workers, JWT authentication, role-based authorization, AI provider abstraction, structured logs, metrics, tests, Dockerized local development, and CI.

## Architecture

```mermaid
flowchart LR
    Client["API Client"] --> API["FastAPI API"]
    API --> Auth["JWT Auth and RBAC"]
    API --> DB[("PostgreSQL")]
    API --> Queue[("Redis Queue")]
    Queue --> Worker["Celery Worker"]
    Worker --> Provider["AI Provider Interface"]
    Provider --> Mock["Mock Provider"]
    Provider --> OpenAI["Optional OpenAI Provider"]
    Worker --> DB
    API --> Metrics["/metrics"]
    API --> Logs["Structured JSON Logs"]
```

## Tech Stack

- Python 3.12+
- FastAPI
- PostgreSQL
- SQLAlchemy 2.x
- Alembic
- Redis
- Celery
- Pydantic settings
- JWT authentication
- Pytest
- Ruff
- Docker Compose
- GitHub Actions

## Features

- Register and login users
- JWT access tokens
- Roles: `user` and `admin`
- Submit workflow jobs
- List jobs for the current user
- Admin users can view all jobs
- Retrieve job status and result
- Cancel pending jobs
- Retry failed jobs
- Background processing through Celery
- Retry handling for transient provider failures
- Mock AI provider by default
- Optional OpenAI provider through environment variables
- Provider usage tracking
- Audit logging
- Health, readiness, and Prometheus-style metrics endpoints
- Structured JSON logs with request IDs

## Local Setup

Create an environment file:

```bash
cp .env.example .env
```

Start dependencies and the application:

```bash
docker compose up --build
```

In another terminal, run migrations:

```bash
docker compose run --rm api alembic upgrade head
```

The API will be available at:

- API: http://localhost:8000
- Swagger docs: http://localhost:8000/docs
- Health: http://localhost:8000/api/v1/health
- Metrics: http://localhost:8000/api/v1/metrics

## API Examples

Register:

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"engineer@example.com","password":"super-secure-password"}'
```

Login:

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"engineer@example.com","password":"super-secure-password"}'
```

Submit a workflow job:

```bash
curl -X POST http://localhost:8000/api/v1/jobs \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_name": "summarize_document",
    "input_payload": {
      "text": "Summarize this document using the configured AI provider."
    },
    "max_attempts": 3
  }'
```

Check job status:

```bash
curl http://localhost:8000/api/v1/jobs/$JOB_ID \
  -H "Authorization: Bearer $TOKEN"
```

Retrieve result:

```bash
curl http://localhost:8000/api/v1/jobs/$JOB_ID/result \
  -H "Authorization: Bearer $TOKEN"
```

Cancel a pending job:

```bash
curl -X POST http://localhost:8000/api/v1/jobs/$JOB_ID/cancel \
  -H "Authorization: Bearer $TOKEN"
```

## Environment Variables

| Variable | Description | Default |
| --- | --- | --- |
| `APP_NAME` | Service name | `AI Workflow Orchestrator` |
| `ENVIRONMENT` | Runtime environment label | `local` |
| `LOG_LEVEL` | Python logging level | `INFO` |
| `DATABASE_URL` | SQLAlchemy database URL | PostgreSQL local URL |
| `REDIS_URL` | Redis URL for readiness checks | Redis local URL |
| `CELERY_BROKER_URL` | Celery broker URL | Redis DB 1 |
| `CELERY_RESULT_BACKEND` | Celery result backend | Redis DB 2 |
| `JWT_SECRET_KEY` | Secret used to sign JWTs | Change in production |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `60` |
| `AI_PROVIDER` | Active provider: `mock` or `openai` | `mock` |
| `OPENAI_API_KEY` | Optional OpenAI API key | empty |
| `OPENAI_MODEL` | Optional OpenAI model name | empty |

API keys and secrets are read only from the environment and are never hardcoded.

## Running Tests

Install development dependencies:

```bash
python -m pip install -e ".[dev]"
```

Run linting:

```bash
ruff check .
```

Run tests:

```bash
pytest
```

The test suite uses SQLite in memory and the mock provider, so tests do not require PostgreSQL, Redis, or AI provider credentials.

## Design Decisions

- The API layer delegates business logic to services instead of embedding database workflow logic in route handlers.
- Workflow execution is isolated behind a provider interface so additional providers can be added without rewriting job orchestration.
- The mock provider is deterministic and enabled by default, making local development and CI reliable.
- Celery handles asynchronous execution and retries while PostgreSQL remains the source of truth for job status.
- Users can only access their own jobs unless their database role is `admin`.
- Structured JSON logs include request IDs to make API and worker activity easier to correlate.
- Metrics are intentionally simple and dependency-light for portfolio readability.

## Scaling Considerations

- Run multiple API containers behind a load balancer.
- Run Celery workers in separate autoscaling pools by workflow type or priority.
- Add queue routing for high-cost or long-running workflows.
- Use idempotency keys for job submission.
- Add tenant IDs to users, jobs, audit logs, and usage rows.
- Store large inputs and outputs in object storage while keeping metadata in PostgreSQL.
- Add rate limits and quota enforcement per user or tenant.
- Export metrics to Prometheus and dashboards to Grafana.
- Use OpenTelemetry traces across API, queue, worker, database, and provider calls.

## Future Improvements

- Multi-step workflow definitions with persisted step state
- Admin APIs for user and tenant management
- Provider-specific cost calculators
- Dead-letter queue inspection
- Webhook callbacks for job completion
- API key authentication for machine clients
- Fine-grained RBAC permissions
- AWS deployment manifests

