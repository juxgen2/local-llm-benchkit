from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def make_client(tmp_path, **settings_kwargs) -> TestClient:
    kwargs = {"data_dir": str(tmp_path / "data"), "_env_file": None}
    kwargs.update(settings_kwargs)
    return TestClient(create_app(Settings(**kwargs)))


def test_health_ok_on_fresh_database(tmp_path) -> None:
    with make_client(tmp_path) as client:
        response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"]
    assert body["database"] == "ok"
    assert body["worker"] == "not_started"


def test_health_alias_under_api_prefix(tmp_path) -> None:
    with make_client(tmp_path) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["database"] == "ok"


def test_health_degraded_when_database_unreachable(tmp_path) -> None:
    broken = str(tmp_path / "no-such-dir" / "db.sqlite3")
    client = make_client(tmp_path, database_url=f"sqlite:///{broken}")
    with client:
        response = client.get("/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "unavailable"


def test_api_unknown_route_returns_stable_error_envelope(tmp_path) -> None:
    with make_client(tmp_path) as client:
        response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "not_found"
    assert error["retryable"] is False
    assert error["request_id"]
