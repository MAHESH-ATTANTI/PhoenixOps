import time

from dashboard.services import health


def make_status_file(tmp_path, state="0", age=0):
    timestamp = int(time.time()) - age

    path = tmp_path / "status.dat"

    content = f"""
info {{
    created={timestamp}
}}

hoststatus {{
    host_name=phoenixops-web-1
    current_state=0
    has_been_checked=1
    last_check={timestamp}
}}

servicestatus {{
    host_name=phoenixops-web-1
    service_description=HTTP Availability
    current_state={state}
    has_been_checked=1
    last_check={timestamp}
}}

servicestatus {{
    host_name=phoenixops-web-1
    service_description=HTTP Content Integrity
    current_state=0
    has_been_checked=1
    last_check={timestamp}
}}
"""

    path.write_text(content, encoding="utf-8")

    return path


def test_parse_nagios_status(tmp_path):
    path = make_status_file(tmp_path)

    blocks = health.parse_nagios_status(path)

    assert len(blocks) == 4


def test_healthy_web_server(tmp_path):
    path = make_status_file(tmp_path)

    result = health.web_health(
        "phoenixops-web-1",
        health.read_nagios_status(path),
    )

    assert result["status"] == "healthy"
    assert len(result["checks"]) == 3


def test_critical_web_server(tmp_path):
    path = make_status_file(
        tmp_path,
        state="2",
    )

    result = health.web_health(
        "phoenixops-web-1",
        health.read_nagios_status(path),
    )

    assert result["status"] == "critical"


def test_warning_web_server(tmp_path):
    path = make_status_file(
        tmp_path,
        state="1",
    )

    result = health.web_health(
        "phoenixops-web-1",
        health.read_nagios_status(path),
    )

    assert result["status"] == "warning"


def test_missing_status_file(tmp_path):
    path = tmp_path / "missing.dat"

    assert health.read_nagios_status(path) is None


def test_stale_status_file(tmp_path):
    path = make_status_file(
        tmp_path,
        age=600,
    )

    assert health.read_nagios_status(path) is None


def test_unknown_host(tmp_path):
    path = make_status_file(tmp_path)

    result = health.web_health(
        "phoenixops-web-2",
        health.read_nagios_status(path),
    )

    assert result["status"] == "unknown"


def test_control_healthy(monkeypatch):
    monkeypatch.setattr(
        health,
        "check_system_service",
        lambda service: "healthy",
    )

    result = health.control_health()

    assert result["status"] == "healthy"
    assert len(result["checks"]) == 6


def test_control_critical(monkeypatch):
    monkeypatch.setattr(
        health,
        "check_system_service",
        lambda service: (
            "critical"
            if service == "nagios4"
            else "healthy"
        ),
    )

    assert health.control_health()[
        "status"
    ] == "critical"


def test_aggregate_status():
    assert health.aggregate_status(
        ["healthy", "unknown"]
    ) == "unknown"

    assert health.aggregate_status(
        ["healthy", "critical"]
    ) == "critical"


def test_infrastructure_inventory(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        health,
        "check_system_service",
        lambda service: "unknown",
    )

    hosts = health.get_infrastructure_health(
        tmp_path / "missing.dat"
    )

    assert len(hosts) == 3

    assert all(
        host["status"] == "unknown"
        for host in hosts
    )


def test_stale_service_check(tmp_path):
    path = make_status_file(tmp_path)

    blocks = health.read_nagios_status(path)

    for block in blocks:
        if block.get("type") == "servicestatus":
            block["last_check"] = "0"

    result = health.web_health(
        "phoenixops-web-1",
        blocks,
    )

    assert result["status"] == "unknown"