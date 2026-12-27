import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = REPO_ROOT / "examples"


def load_package(name: str) -> dict:
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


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
    client = TestClient(create_app(Settings(**kwargs)))
    client.__enter__()  # start lifespan so app.state.engine exists
    return client


def import_example(client: TestClient, name: str):
    return client.post("/api/packages/import", json=load_package(name))


def test_import_four_reference_packages_twelve_cases(tmp_path):
    client = make_client(tmp_path)
    total_cases = 0
    for name in ("calcul", "myxp", "scores", "tri-support"):
        response = import_example(client, name)
        assert response.status_code == 201, response.text
        exported = client.get(f"/api/packages/{response.json()['id']}")
        assert exported.status_code == 200
        assert len(exported.json()["cases"]) == 3
        total_cases += len(exported.json()["cases"])
    assert total_cases == 12
    assert client.get("/api/datasets").json()["total"] == 4
    assert client.get("/api/benchmarks").json()["total"] == 4


def test_reimport_identical_is_idempotent(tmp_path):
    client = make_client(tmp_path)
    assert import_example(client, "calcul").status_code == 201
    second = import_example(client, "calcul")
    assert second.status_code == 200
    assert client.get("/api/datasets").json()["total"] == 1
    assert client.get("/api/datasets").json()["items"][0]["version_count"] == 1


def test_import_same_slug_version_different_content_conflicts(tmp_path):
    client = make_client(tmp_path)
    assert import_example(client, "calcul").status_code == 201
    changed = load_package("calcul")
    changed["cases"][0]["expected"] = 999
    response = client.post("/api/packages/import", json=changed)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "version_conflict"


def test_import_same_content_new_version_number_conflicts(tmp_path):
    client = make_client(tmp_path)
    assert import_example(client, "calcul").status_code == 201
    changed = load_package("calcul")
    changed["version"] = 2
    assert client.post("/api/packages/import", json=changed).status_code == 409


def test_validate_does_not_persist_and_reports_errors(tmp_path):
    client = make_client(tmp_path)
    bad = load_package("calcul")
    bad["rules"][0]["weight"] = 0
    response = client.post("/api/packages/validate", json=bad)
    assert response.status_code == 200
    assert response.json()["valid"] is False
    assert any(e["code"] == "invalid_weight" for e in response.json()["errors"])
    assert client.get("/api/datasets").json()["total"] == 0
    assert (
        client.post("/api/packages/validate", json=load_package("calcul")).json()["summary"][
            "case_count"
        ]
        == 3
    )


def test_invalid_import_is_atomic(tmp_path):
    client = make_client(tmp_path)
    bad = load_package("calcul")
    bad["cases"][1]["input"] = ""
    assert client.post("/api/packages/import", json=bad).status_code == 422
    assert client.get("/api/datasets").json()["total"] == 0
    assert client.get("/api/benchmarks").json()["total"] == 0


def test_duplicate_json_keys_rejected(tmp_path):
    client = make_client(tmp_path)
    raw = b'{"schema_version": 1, "schema_version": 1}'
    response = client.post(
        "/api/packages/import", content=raw, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["errors"][0]["code"] == "duplicate_key"


def test_remote_schema_ref_rejected_without_persistence(tmp_path):
    client = make_client(tmp_path)
    package = load_package("myxp")
    package["output_schema"] = {"$ref": "https://example.com/remote.json"}
    assert client.post("/api/packages/import", json=package).status_code == 422
    assert client.get("/api/datasets").json()["total"] == 0


def test_dataset_draft_publish_and_no_change_detection(tmp_path):
    client = make_client(tmp_path)
    created = client.post(
        "/api/datasets",
        json={
            "slug": "draft-ds",
            "cases": [
                {"id": "01", "input": "1+1", "expected": 2},
                {"id": "02", "input": "2+2", "expected": 4},
            ],
        },
    )
    assert created.status_code == 201, created.text
    dataset_id = created.json()["id"]
    published = client.post(f"/api/datasets/{dataset_id}/versions")
    assert published.status_code == 201
    assert published.json()["version"] == 1
    # Same content, new version number: still a no-change publication.
    assert (
        client.post(f"/api/datasets/{dataset_id}/versions", json={"version": 7}).status_code == 409
    )
    # Editing the draft does not touch the published version.
    patched = client.patch(
        f"/api/datasets/{dataset_id}",
        json={
            "cases": [
                {"id": "01", "input": "1+1", "expected": 2},
                {"id": "02", "input": "2+2", "expected": 5},
            ]
        },
    )
    assert patched.status_code == 200
    detail = client.get(f"/api/datasets/{dataset_id}/versions/1").json()
    assert detail["cases"][1]["expected"] == 4
    assert client.post(f"/api/datasets/{dataset_id}/versions").status_code == 201


def test_benchmark_publish_requires_pinned_dataset_version(tmp_path):
    client = make_client(tmp_path)
    created = client.post(
        "/api/datasets",
        json={"slug": "bench-ds", "cases": [{"id": "01", "input": "1+1", "expected": 2}]},
    )
    dataset_id = created.json()["id"]
    version_id = client.post(f"/api/datasets/{dataset_id}/versions").json()["id"]
    benchmark = client.post(
        "/api/benchmarks",
        json={
            "slug": "bench-1",
            "system_prompt": "Answer.",
            "output_format": "number",
            "pass_threshold": 1,
            "rules": [
                {
                    "id": "s",
                    "op": "abs_tol",
                    "pointer": "",
                    "weight": 1,
                    "required": True,
                    "tolerance": 0,
                }
            ],
        },
    )
    assert benchmark.status_code == 201
    benchmark_id = benchmark.json()["id"]
    assert client.post(f"/api/benchmarks/{benchmark_id}/versions").status_code == 422
    assert (
        client.patch(
            f"/api/benchmarks/{benchmark_id}", json={"dataset_version_id": version_id}
        ).status_code
        == 200
    )
    published = client.post(f"/api/benchmarks/{benchmark_id}/versions")
    assert published.status_code == 201, published.text
    assert published.json()["evaluator_version"] == "1"


def test_export_round_trip_is_idempotent(tmp_path):
    client = make_client(tmp_path)
    version_id = import_example(client, "scores").json()["id"]
    exported = client.get(f"/api/packages/{version_id}").json()
    assert len(exported["cases"]) == 3
    again = client.post("/api/packages/import", json=exported)
    assert again.status_code == 200
    assert again.json()["id"] == version_id


def test_import_never_overwrites_existing_draft(tmp_path):
    client = make_client(tmp_path)
    client.post(
        "/api/datasets",
        json={"slug": "calcul", "cases": [{"id": "x", "input": "draft only", "expected": 0}]},
    )
    assert import_example(client, "calcul").status_code == 201
    item = [d for d in client.get("/api/datasets").json()["items"] if d["slug"] == "calcul"][0]
    assert item["draft_cases"] == [{"id": "x", "input": "draft only", "expected": 0}]
    assert item["version_count"] == 1


def test_oversize_multipart_upload_rejected(tmp_path):
    client = make_client(tmp_path, max_package_bytes=10)
    response = client.post(
        "/api/packages/import",
        files={
            "file": (
                "big.jsonl",
                b'{"id": "01", "input": "x", "expected": 1}\n',
                "application/x-ndjson",
            )
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "package_too_large"


def test_jsonl_and_csv_imports_via_multipart(tmp_path):
    client = make_client(tmp_path)
    common = {
        "slug": "addition",
        "version": "1",
        "system_prompt": "Answer.",
        "output_format": "number",
        "pass_threshold": "1",
        "rules": (
            '[{"id":"s","op":"abs_tol","pointer":"","weight":1,"required":true,"tolerance":0}]'
        ),
    }
    jsonl = (
        b'{"id": "01", "input": "47 + 18", "expected": 65}\n'
        b'{"id": "02", "input": "-5 + 2", "expected": -3}\n'
    )
    response = client.post(
        "/api/packages/import",
        files={"file": ("addition.jsonl", jsonl, "application/x-ndjson")},
        data=common,
    )
    assert response.status_code == 201, response.text
    csv_data = b"id,input,expected_json\n01,1+1,2\n02,2+2,4\n"
    response = client.post(
        "/api/packages/import",
        files={"file": ("calc.csv", csv_data, "text/csv")},
        data={**common, "slug": "calc-csv"},
    )
    assert response.status_code == 201, response.text
    assert client.get("/api/datasets").json()["total"] == 2


def test_size_and_case_limits(tmp_path):
    client = make_client(tmp_path, max_package_bytes=10)
    assert client.post("/api/packages/import", json=load_package("calcul")).status_code == 422
    client = make_client(tmp_path / "second", max_cases=1)
    response = client.post("/api/packages/import", json=load_package("calcul"))
    assert response.status_code == 422
    assert any(e["code"] == "too_many_cases" for e in response.json()["error"]["errors"])


def _service_sessionmaker(tmp_path):
    data_dir = tmp_path / "data"
    _migrate(data_dir)
    from app.db import create_engine_for, get_sessionmaker

    engine = create_engine_for(f"sqlite:///{data_dir / 'llm-benchkit.db'}")
    return get_sessionmaker(engine), engine


def test_concurrent_identical_imports_are_idempotent(tmp_path):
    import threading

    from app.core.errors import ApiError
    from app.services import datasets as svc

    sessionmaker, engine = _service_sessionmaker(tmp_path)
    package = load_package("calcul")
    barrier = threading.Barrier(2)
    outcomes: list[tuple[str, Any]] = []

    def worker():
        session = sessionmaker()
        try:
            barrier.wait(timeout=10)
            version, status = svc.import_package(session, package)
            outcomes.append(("ok", status, version.id))
        except ApiError as exc:
            outcomes.append(("error", exc.status_code, exc.code))
        finally:
            session.close()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert sorted(outcomes) == [("ok", 200, outcomes[0][2]), ("ok", 201, outcomes[0][2])] or sorted(
        status for _, status, _ in outcomes
    ) == [200, 201]
    with sessionmaker() as session:
        from sqlalchemy import func, select

        from app.db.models import BenchmarkVersion

        assert session.scalar(select(func.count()).select_from(BenchmarkVersion)) == 1
    engine.dispose()


def test_concurrent_publications_of_same_content_conflict(tmp_path):
    import threading

    from app.core.errors import ApiError
    from app.services import datasets as svc

    sessionmaker, engine = _service_sessionmaker(tmp_path)
    with sessionmaker() as session:
        dataset = svc.create_dataset(
            session, {"slug": "race", "cases": [{"id": "01", "input": "1+1", "expected": 2}]}
        )
        dataset_id = dataset.id
    barrier = threading.Barrier(2)
    outcomes: list[tuple[int, str]] = []

    def worker(version_number):
        session = sessionmaker()
        try:
            barrier.wait(timeout=10)
            svc.publish_dataset(session, dataset_id, version=version_number)
            outcomes.append((201, "published"))
        except ApiError as exc:
            outcomes.append((exc.status_code, exc.code))
        finally:
            session.close()

    threads = [threading.Thread(target=worker, args=(n,)) for n in (1, 2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert sorted(status for status, _ in outcomes) == [201, 409]
    engine.dispose()
