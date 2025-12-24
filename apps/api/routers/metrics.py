from fastapi import APIRouter
from fastapi.responses import PlainTextResponse
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

router = APIRouter(tags=["metrics"])

# Define metrics
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

AGENT_RUNS_TOTAL = Counter(
    "agent_runs_total",
    "Total agent runs",
    ["agent_id", "status"],
)

AGENT_RUN_DURATION = Histogram(
    "agent_run_duration_seconds",
    "Agent run duration in seconds",
    ["agent_id"],
    buckets=[1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0],
)

ACTIVE_AGENT_RUNS = Gauge(
    "active_agent_runs",
    "Currently running agent executions",
)


@router.get("/metrics", response_class=PlainTextResponse)
async def get_metrics() -> PlainTextResponse:
    """Expose Prometheus metrics."""
    return PlainTextResponse(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


# Helper functions for recording metrics
def record_request(method: str, endpoint: str, status: int):
    """Record an HTTP request."""
    REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status).inc()


def record_request_latency(method: str, endpoint: str, duration: float):
    """Record HTTP request latency."""
    REQUEST_LATENCY.labels(method=method, endpoint=endpoint).observe(duration)


def record_agent_run(agent_id: str, status: str, duration: float | None = None):
    """Record an agent run."""
    AGENT_RUNS_TOTAL.labels(agent_id=agent_id, status=status).inc()
    if duration is not None:
        AGENT_RUN_DURATION.labels(agent_id=agent_id).observe(duration)


def increment_active_runs():
    """Increment active agent runs counter."""
    ACTIVE_AGENT_RUNS.inc()


def decrement_active_runs():
    """Decrement active agent runs counter."""
    ACTIVE_AGENT_RUNS.dec()
