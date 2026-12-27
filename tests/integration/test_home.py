from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_home_empty_state_is_useful_and_dark_by_default(tmp_path) -> None:
    client = TestClient(create_app(Settings(data_dir=str(tmp_path / "data"), _env_file=None)))
    with client:
        response = client.get("/")
    assert response.status_code == 200
    html = response.text
    assert "LLM BenchKit" in html
    assert 'data-theme="dark"' in html
    assert "No servers configured yet" in html
    assert 'href="/docs"' in html
    assert 'href="/health"' in html


def test_static_stylesheet_is_served_locally(tmp_path) -> None:
    client = TestClient(create_app(Settings(data_dir=str(tmp_path / "data"), _env_file=None)))
    with client:
        response = client.get("/static/css/app.css")
    assert response.status_code == 200
    assert "--background" in response.text
    assert "http" not in response.text.split("{")[0]


def test_openapi_document_is_published(tmp_path) -> None:
    client = TestClient(create_app(Settings(data_dir=str(tmp_path / "data"), _env_file=None)))
    with client:
        response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.json()["info"]["title"] == "LLM BenchKit"
