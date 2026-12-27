import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_defaults_are_local_and_safe() -> None:
    settings = Settings(_env_file=None)
    assert settings.host == "127.0.0.1"
    assert settings.port == 8765
    assert str(settings.data_dir) == "data"
    assert settings.database_url.endswith("data/llm-benchkit.db")
    assert settings.debug is False


def test_env_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLMBENCHKIT_HOST", "localhost")
    monkeypatch.setenv("LLMBENCHKIT_PORT", "9000")
    monkeypatch.setenv("LLMBENCHKIT_DATA_DIR", "/tmp/llm-benchkit-test")
    settings = Settings()
    assert settings.host == "localhost"
    assert settings.port == 9000
    assert str(settings.data_dir) == "/tmp/llm-benchkit-test"
    assert settings.database_url.endswith("/tmp/llm-benchkit-test/llm-benchkit.db")


def test_non_local_host_rejected_by_default() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, host="198.51.100.10")


def test_non_local_host_allowed_with_explicit_opt_in() -> None:
    settings = Settings(_env_file=None, host="198.51.100.10", allow_non_local=True)
    assert settings.host == "198.51.100.10"


def test_explicit_database_url_wins_over_data_dir() -> None:
    settings = Settings(
        _env_file=None,
        data_dir="/tmp/unused",
        database_url="sqlite:////tmp/explicit.db",
    )
    assert settings.database_url == "sqlite:////tmp/explicit.db"
