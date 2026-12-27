import json
import os
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]


def make_client(tmp_path) -> TestClient:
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
    client.__enter__()
    return client


def test_datasets_page_lists_imported_catalogue(tmp_path):
    client = make_client(tmp_path)
    response = client.post(
        "/api/packages/import",
        json=json.loads((REPO_ROOT / "examples" / "calcul.json").read_text()),
    )
    assert response.status_code == 201
    page = client.get("/datasets")
    assert page.status_code == 200
    assert "calcul" in page.text
    assert "content_hash" not in page.text
    assert "hash" not in page.text.lower()


def test_editor_shows_references_and_published_hash(tmp_path):
    client = make_client(tmp_path)
    created = client.post(
        "/api/datasets",
        json={"slug": "editor-ds", "cases": [{"id": "01", "input": "1+1", "expected": 2}]},
    )
    dataset_id = created.json()["id"]
    published = client.post(f"/api/datasets/{dataset_id}/versions").json()
    editor = client.get(f"/datasets/{dataset_id}")
    assert editor.status_code == 200
    assert dataset_id in editor.text
    assert published["content_hash"] in editor.text
    assert client.get("/benchmarks/does-not-exist").status_code == 404
