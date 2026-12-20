# AppHealthIQ

AppHealthIQ is an API-only application health monitoring service that transforms raw CPU, memory, and database connection utilization metrics — sourced from centralized observability platforms (Dynatrace and Prometheus) — into a unified, weighted health score (0–100) and an actionable four-tier health status classification (Excellent / Good / Fair / Poor) plus UNKNOWN per application instance. It enables DevOps engineers, SREs, platform engineers, and CI/CD automation to assess application readiness, detect resource saturation, and make informed deployment routing decisions through secure, read-only GET REST APIs.

## Setup

```bash
# Install the package and all dependencies
pip install -e .

# Install with development dependencies (testing tools)
pip install -e ".[dev]"

# Start the application
uvicorn apphealthiq.main:app --host 0.0.0.0 --port 8000

# Verify the liveness endpoint
curl http://localhost:8000/api/v1/health/live
# Expected: {"status": "alive"}
```

## Project Structure

```
src/apphealthiq/
├── __init__.py
├── main.py          # FastAPI application entrypoint
├── api/             # Router definitions and response models
├── auth/            # Authentication and authorization middleware
├── scoring/         # Health score calculation engine
├── adapters/        # MetricsProvider interface and adapters
├── webhooks/        # Webhook integrations (placeholder)
├── audit/           # Structured audit logging
└── config/          # Application configuration
```
