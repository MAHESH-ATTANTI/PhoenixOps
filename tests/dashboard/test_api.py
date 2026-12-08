from fastapi.testclient import TestClient

from dashboard.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "PhoenixOps" in response.text


def test_info():
    response = client.get("/api/info")

    assert response.status_code == 200
    assert response.json()["project"] == "PhoenixOps"


def test_health():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_infrastructure():
    response = client.get("/api/infrastructure")

    assert response.status_code == 200

    data = response.json()

    assert data["total_hosts"] == 3
    assert len(data["hosts"]) == 3


def test_host_names():
    response = client.get("/api/infrastructure")

    hosts = {
        host["hostname"]
        for host in response.json()["hosts"]
    }

    assert hosts == {
        "phoenixops-control",
        "phoenixops-web-1",
        "phoenixops-web-2",
    }


def test_security_headers():
    response = client.get("/")

    assert response.headers[
        "X-Content-Type-Options"
    ] == "nosniff"

    assert response.headers[
        "X-Frame-Options"
    ] == "DENY"

    assert response.headers[
        "Cache-Control"
    ] == "no-store"

    assert "default-src 'self'" in response.headers[
        "Content-Security-Policy"
    ]


def test_read_only_api():
    response = client.post("/api/infrastructure")

    assert response.status_code == 405


def test_unknown_health_not_reported_as_healthy(monkeypatch):
    from dashboard.services import health

    monkeypatch.setattr(
        health,
        "check_system_service",
        lambda service: "unknown",
    )

    monkeypatch.setattr(
        health,
        "read_nagios_status",
        lambda path: None,
    )

    response = client.get("/api/infrastructure")

    assert all(
        host["status"] == "unknown"
        for host in response.json()["hosts"]
    )


def test_stylesheet():
    response = client.get("/static/style.css")

    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]


def test_javascript():
    response = client.get("/static/app.js")

    assert response.status_code == 200
    assert "refreshDashboard" in response.text