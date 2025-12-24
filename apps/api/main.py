from fastapi import FastAPI

from apps.api.middleware import RequestLoggingMiddleware
from apps.api.routers import agents_router, auth_router, memory_router, metrics_router
from apps.api.telemetry import setup_logging, setup_telemetry
from core.config import settings

# Setup structured logging
setup_logging()

app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
)

# Setup OpenTelemetry tracing
setup_telemetry(app)

# Add middleware
app.add_middleware(RequestLoggingMiddleware)

# Include routers
app.include_router(auth_router)
app.include_router(agents_router)
app.include_router(memory_router)
app.include_router(metrics_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}
