from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from dashboard.config import (
    PROJECT_NAME,
    ENVIRONMENT,
    REGION,
    VERSION,
    STATIC_DIR,
)

from dashboard.services.health import (
    get_infrastructure_health,
)

app = FastAPI(
    title="PhoenixOps Dashboard API",
    description=(
        "Read-only observability API for "
        "self-healing web infrastructure"
    ),
    version=VERSION,
    redoc_url=None,
)

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static",
)


@app.get("/", include_in_schema=False)
def root():
    return FileResponse(
        STATIC_DIR / "index.html",
        media_type="text/html",
    )


@app.get("/api/info")
def info():
    return {
        "project": PROJECT_NAME,
        "application": "Infrastructure Dashboard",
        "version": VERSION,
        "environment": ENVIRONMENT,
        "status": "running",
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "component": "dashboard-api",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
    }


@app.get("/api/infrastructure")
def infrastructure():
    hosts = get_infrastructure_health()

    return {
        "project": PROJECT_NAME,
        "environment": ENVIRONMENT,
        "region": REGION,
        "total_hosts": len(hosts),
        "healthy_hosts": sum(
            host["status"] == "healthy"
            for host in hosts
        ),
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "hosts": hosts,
    }


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"

    if request.url.path not in {
        "/docs",
        "/docs/oauth2-redirect",
    }:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self'; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'none'; "
            "frame-ancestors 'none'; "
            "form-action 'none'"
        )

    return response


@app.exception_handler(500)
async def internal_error(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal dashboard error"
        },
    )

from dashboard.services.metrics import (
    get_recovery_analytics,
)

from dashboard.services.incidents import (
    get_incident_history,
)


@app.get("/api/analytics")
def analytics():
    return get_recovery_analytics()


@app.get("/api/incidents")
def incidents():
    return get_incident_history()