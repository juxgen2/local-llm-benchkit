import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_servers_page_renders_seeded_machine_and_server(tmp_path) -> None:
    data_dir = tmp_path / "data"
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
    client = TestClient(create_app(Settings(data_dir=str(data_dir), _env_file=None)))
    with client:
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
        client.post(
            "/api/servers",
            json={
                "machine_id": machine["id"],
                "label": "LM Studio A",
                "base_url": "http://127.0.0.1:1234",
            },
        )
        response = client.get("/servers")
    assert response.status_code == 200
    assert "Servers" in response.text
    assert "Studio A" in response.text
    assert "LM Studio A" in response.text
    assert 'href="/servers"' in response.text
