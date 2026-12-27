import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]
RECIPE = REPO_ROOT / "recette"
SENTINEL = "sentinel-secret-value-42"


def load_fixture(name: str) -> dict:
    return json.loads((RECIPE / name).read_text(encoding="utf-8"))


class FakeLmStudio:
    """MockTransport handler serving a configurable inventory payload."""

    def __init__(self, payload: dict | None = None, status: int = 200) -> None:
        self.payload = payload if payload is not None else load_fixture("server-a.json")
        self.status = status
        self.requests: list[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.status != 200:
            return httpx.Response(self.status, json={"error": "upstream"})
        return httpx.Response(200, json=self.payload)


def _migrate(data_dir: Path) -> None:
    env = {
        **os.environ,
        "LLMBENCHKIT_DATA_DIR": str(data_dir),
        "LLMBENCHKIT_DATABASE_URL": f"sqlite:///{data_dir / 'llm-benchkit.db'}",
    }
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=REPO_ROOT,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )


def make_client(tmp_path, **settings_kwargs) -> TestClient:
    kwargs = {"data_dir": str(tmp_path / "data"), "_env_file": None}
    kwargs.update(settings_kwargs)
    _migrate(tmp_path / "data")
    app = create_app(Settings(**kwargs))
    return TestClient(app)


def seed_machine_and_server(
    client: TestClient, base_url: str = "http://127.0.0.1:1234", **server_kwargs
):
    machine = client.post(
        "/api/machines",
        json={
            "label": "Studio A",
            "chip": "M5 Ultra",
            "ram_gib": 96,
            "os": "macOS",
            "resource_group": "studio-a",
        },
    ).json()
    payload = {"machine_id": machine["id"], "label": "LM Studio A", "base_url": base_url}
    payload.update(server_kwargs)
    server = client.post("/api/servers", json=payload).json()
    return machine, server


def install_fake(client: TestClient, fake: FakeLmStudio) -> None:
    client.app.state.lmstudio_transport = httpx.MockTransport(fake.handler)
    client.app.state.lmstudio_resolver = lambda _host: ["127.0.0.1"]  # noqa: E731


def test_create_machine_and_server_normalizes_url(tmp_path) -> None:
    with make_client(tmp_path) as client:
        machine, server = seed_machine_and_server(client, "http://127.0.0.1:1234/")
    assert machine["resource_group"] == "studio-a"
    assert server["base_url"] == "http://127.0.0.1:1234"
    assert server["enabled"] is True
    assert server["health"] == "unknown"


def test_duplicate_normalized_server_url_is_409(tmp_path) -> None:
    with make_client(tmp_path) as client:
        seed_machine_and_server(client)
        machine2 = client.post(
            "/api/machines",
            json={"label": "Other", "resource_group": "other"},
        ).json()
        response = client.post(
            "/api/servers",
            json={
                "machine_id": machine2["id"],
                "label": "Dup",
                "base_url": "http://127.0.0.1:1234/",
            },
        )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "duplicate_server_url"


def test_server_with_api_path_url_is_422(tmp_path) -> None:
    with make_client(tmp_path) as client:
        machine = client.post("/api/machines", json={"label": "M", "resource_group": "m"}).json()
        response = client.post(
            "/api/servers",
            json={
                "machine_id": machine["id"],
                "label": "Bad",
                "base_url": "http://127.0.0.1:1234/api/v1/models",
            },
        )
    assert response.status_code == 422
    assert response.json()["error"]["field"] == "base_url"


def test_server_for_unknown_machine_is_404(tmp_path) -> None:
    with make_client(tmp_path) as client:
        response = client.post(
            "/api/servers",
            json={"machine_id": "missing", "label": "X", "base_url": "http://127.0.0.1:1234"},
        )
    assert response.status_code == 404


def test_sync_populates_models_instances_and_marks_health(tmp_path) -> None:
    fake = FakeLmStudio()
    with make_client(tmp_path) as client:
        install_fake(client, fake)
        _, server = seed_machine_and_server(client)
        response = client.post(f"/api/servers/{server['id']}/sync")
        assert response.status_code == 200
        body = response.json()
        assert body["models_seen"] == 3
        assert body["llm_count"] == 2
        assert body["health"] == "ok"
        models = client.get(f"/api/servers/{server['id']}/models").json()["items"]
    by_key = {m["model_key"]: m for m in models}
    assert by_key["fixture/alpha"]["available"] is True
    assert by_key["fixture/alpha"]["eligible"] is True
    assert by_key["fixture/alpha"]["selected_default"] is False  # never auto-checked
    assert by_key["fixture/alpha"]["instances"][0]["remote_id"] == "fixture/alpha"
    assert by_key["fixture/beta"]["instances"] == []
    assert by_key["fixture/embed"]["eligible"] is False


def test_second_sync_is_idempotent_and_two_servers_stay_distinct(tmp_path) -> None:
    with make_client(tmp_path) as client:
        fake_a, fake_b = (
            FakeLmStudio(load_fixture("server-a.json")),
            FakeLmStudio(load_fixture("server-b.json")),
        )
        install_fake(client, fake_a)
        _, server_a = seed_machine_and_server(client, "http://127.0.0.1:1234")
        client.post(f"/api/servers/{server_a['id']}/sync")
        client.post(f"/api/servers/{server_a['id']}/sync")
        assert len(client.get(f"/api/servers/{server_a['id']}/models").json()["items"]) == 3

        client.app.state.lmstudio_transport = httpx.MockTransport(fake_b.handler)
        _, server_b = seed_machine_and_server(client, "http://127.0.0.2:1234")
        client.post(f"/api/servers/{server_b['id']}/sync")
        models_b = client.get(f"/api/servers/{server_b['id']}/models").json()["items"]
    assert len(models_b) == 1
    assert models_b[0]["model_key"] == "fixture/alpha"
    assert (
        models_b[0]["id"]
        != client.get(f"/api/servers/{server_a['id']}/models").json()["items"][0]["id"]
    )


def test_sync_marks_absent_models_unavailable_but_keeps_preferences(tmp_path) -> None:
    fake = FakeLmStudio(load_fixture("server-a.json"))
    with make_client(tmp_path) as client:
        install_fake(client, fake)
        _, server = seed_machine_and_server(client)
        client.post(f"/api/servers/{server['id']}/sync")
        models = client.get(f"/api/servers/{server['id']}/models").json()["items"]
        beta_id = next(m["id"] for m in models if m["model_key"] == "fixture/beta")
        client.put(f"/api/servers/{server['id']}/defaults", json={"model_ids": [beta_id]})
        # Next sync: beta disappears from the inventory.
        fake.payload = {"models": [load_fixture("server-a.json")["models"][0]]}
        client.post(f"/api/servers/{server['id']}/sync")
        models = client.get(f"/api/servers/{server['id']}/models").json()["items"]
    beta = next(m for m in models if m["model_key"] == "fixture/beta")
    assert beta["available"] is False
    assert beta["selected_default"] is True  # preference preserved


def test_sync_401_preserves_cache_and_records_health(tmp_path) -> None:
    fake = FakeLmStudio()
    with make_client(tmp_path) as client:
        install_fake(client, fake)
        _, server = seed_machine_and_server(client)
        client.post(f"/api/servers/{server['id']}/sync")
        fake.status = 401
        response = client.post(f"/api/servers/{server['id']}/sync")
        assert response.status_code == 502
        assert response.json()["error"]["code"] == "upstream_auth"
        assert response.json()["error"]["retryable"] is False
        models = client.get(f"/api/servers/{server['id']}/models").json()["items"]
        assert len(models) == 3
        servers = client.get("/api/servers").json()["items"]
        assert servers[0]["health"] == "auth_failed"


def test_sync_network_failure_preserves_cache(tmp_path) -> None:
    def broken(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=_request)

    with make_client(tmp_path) as client:
        install_fake(client, FakeLmStudio())
        _, server = seed_machine_and_server(client)
        client.post(f"/api/servers/{server['id']}/sync")
        client.app.state.lmstudio_transport = httpx.MockTransport(broken)
        response = client.post(f"/api/servers/{server['id']}/sync")
        assert response.status_code == 502
        assert response.json()["error"]["code"] == "upstream_network"
        assert len(client.get(f"/api/servers/{server['id']}/models").json()["items"]) == 3


def test_test_endpoint_reports_without_mutating_catalogue(tmp_path) -> None:
    fake = FakeLmStudio()
    with make_client(tmp_path) as client:
        install_fake(client, fake)
        _, server = seed_machine_and_server(client)
        response = client.post(f"/api/servers/{server['id']}/test")
        assert response.status_code == 200
        assert response.json() == {"reachable": True, "models_seen": 3, "llm_count": 2}
        assert client.get(f"/api/servers/{server['id']}/models").json()["items"] == []


def test_defaults_full_replacement_is_atomic(tmp_path) -> None:
    with make_client(tmp_path) as client:
        install_fake(client, FakeLmStudio())
        _, server = seed_machine_and_server(client)
        client.post(f"/api/servers/{server['id']}/sync")
        models = client.get(f"/api/servers/{server['id']}/models").json()["items"]
        alpha = next(m for m in models if m["model_key"] == "fixture/alpha")
        beta = next(m for m in models if m["model_key"] == "fixture/beta")
        client.put(f"/api/servers/{server['id']}/defaults", json={"model_ids": [alpha["id"]]})
        client.put(f"/api/servers/{server['id']}/defaults", json={"model_ids": [beta["id"]]})
        models = client.get(f"/api/servers/{server['id']}/models").json()["items"]
    selected = {m["model_key"] for m in models if m["selected_default"]}
    assert selected == {"fixture/beta"}


def test_defaults_visible_scope_preserves_hidden_selections(tmp_path) -> None:
    with make_client(tmp_path) as client:
        install_fake(client, FakeLmStudio())
        _, server = seed_machine_and_server(client)
        client.post(f"/api/servers/{server['id']}/sync")
        models = client.get(f"/api/servers/{server['id']}/models").json()["items"]
        by_key = {m["model_key"]: m for m in models}
        client.put(
            f"/api/servers/{server['id']}/defaults",
            json={"model_ids": [by_key["fixture/alpha"]["id"], by_key["fixture/beta"]["id"]]},
        )
        # User filtered to alpha only and unchecked it; beta stays selected.
        response = client.put(
            f"/api/servers/{server['id']}/defaults",
            json={
                "model_ids": [],
                "visible_model_ids": [by_key["fixture/alpha"]["id"]],
            },
        )
        assert response.status_code == 200
        models = client.get(f"/api/servers/{server['id']}/models").json()["items"]
    selected = {m["model_key"] for m in models if m["selected_default"]}
    assert selected == {"fixture/beta"}


def test_defaults_rejects_non_eligible_and_foreign_models(tmp_path) -> None:
    with make_client(tmp_path) as client:
        install_fake(client, FakeLmStudio())
        _, server = seed_machine_and_server(client)
        client.post(f"/api/servers/{server['id']}/sync")
        embed = next(
            m
            for m in client.get(f"/api/servers/{server['id']}/models").json()["items"]
            if m["model_key"] == "fixture/embed"
        )
        assert (
            client.put(
                f"/api/servers/{server['id']}/defaults", json={"model_ids": [embed["id"]]}
            ).status_code
            == 422
        )
        assert (
            client.put(
                f"/api/servers/{server['id']}/defaults", json={"model_ids": ["foreign-id"]}
            ).status_code
            == 422
        )


def test_disabling_server_preserves_defaults(tmp_path) -> None:
    with make_client(tmp_path) as client:
        install_fake(client, FakeLmStudio())
        _, server = seed_machine_and_server(client)
        client.post(f"/api/servers/{server['id']}/sync")
        models = client.get(f"/api/servers/{server['id']}/models").json()["items"]
        client.put(
            f"/api/servers/{server['id']}/defaults",
            json={"model_ids": [models[0]["id"]]},
        )
        response = client.patch(f"/api/servers/{server['id']}", json={"enabled": False})
        assert response.json()["enabled"] is False
        models = client.get(f"/api/servers/{server['id']}/models").json()["items"]
    assert any(m["selected_default"] for m in models)


def test_secret_is_sent_as_bearer_and_never_stored(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LLMBENCHKIT_SECRET_TESTKEY", SENTINEL)
    fake = FakeLmStudio()
    with make_client(tmp_path) as client:
        install_fake(client, fake)
        _, server = seed_machine_and_server(client, secret_ref="TESTKEY")
        response = client.post(f"/api/servers/{server['id']}/sync")
        assert response.status_code == 200
        assert fake.requests[0].headers["Authorization"] == f"Bearer {SENTINEL}"
        assert SENTINEL not in response.text
        assert SENTINEL not in client.get("/api/servers").text
        db = tmp_path / "data" / "llm-benchkit.db"
        assert SENTINEL.encode() not in db.read_bytes()


def test_private_ip_rejected_by_default_and_accepted_with_opt_in(tmp_path) -> None:
    with make_client(tmp_path) as client:
        machine = client.post("/api/machines", json={"label": "M", "resource_group": "m"}).json()
        response = client.post(
            "/api/servers",
            json={
                "machine_id": machine["id"],
                "label": "LAN",
                "base_url": "http://192.168.1.10:1234",
            },
        )
    assert response.status_code == 422
    with make_client(tmp_path, allow_private_networks=True) as client:
        machine = client.post("/api/machines", json={"label": "M", "resource_group": "m2"}).json()
        response = client.post(
            "/api/servers",
            json={
                "machine_id": machine["id"],
                "label": "LAN",
                "base_url": "http://192.168.1.10:1234",
            },
        )
    assert response.status_code == 201


def test_machine_archival_and_identity_change_guard(tmp_path) -> None:
    with make_client(tmp_path) as client:
        machine = client.post("/api/machines", json={"label": "M", "resource_group": "m1"}).json()
        assert (
            client.patch(f"/api/machines/{machine['id']}", json={"archived": True}).json()[
                "archived_at"
            ]
            is not None
        )
        conflict = client.patch(f"/api/machines/{machine['id']}", json={"resource_group": "m2"})
        assert conflict.status_code == 409
        ok = client.patch(
            f"/api/machines/{machine['id']}",
            json={"resource_group": "m2", "confirm_new_identity": True},
        )
        assert ok.status_code == 200
        assert ok.json()["resource_group"] == "m2"
