import os
import sqlite3
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def run_alembic(database_url: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "LLMBENCHKIT_DATABASE_URL": database_url}
    return subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_fresh_database_migrates_and_is_idempotent(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'fresh.db'}"
    first = run_alembic(database_url)
    assert first.returncode == 0, first.stderr
    second = run_alembic(database_url)
    assert second.returncode == 0, second.stderr
    with sqlite3.connect(tmp_path / "fresh.db") as connection:
        rows = connection.execute("SELECT version_num FROM alembic_version").fetchall()
    assert len(rows) == 1
    assert rows[0][0]
