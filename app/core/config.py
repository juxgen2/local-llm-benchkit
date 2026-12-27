"""Application configuration.

Settings come from environment variables prefixed with ``LLMBENCHKIT_``.
The server binds to a loopback address by default; a non-local host is
rejected unless explicitly opted in, matching the local-first contract.
"""

from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.version import __version__

LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LLMBENCHKIT_")

    app_name: str = "LLM BenchKit"
    app_version: str = __version__
    debug: bool = False
    host: str = "127.0.0.1"
    port: int = Field(default=8765, ge=1, le=65535)
    data_dir: Path = Path("data")
    database_url: str | None = None
    allow_non_local: bool = False
    allow_private_networks: bool = False
    # Package import limits (spec 5.1): 10 MiB and 10_000 cases by default.
    max_package_bytes: int = Field(default=10 * 1024 * 1024, ge=1)
    max_cases: int = Field(default=10_000, ge=1)

    @model_validator(mode="after")
    def _validate_local_binding_and_resolve_url(self) -> "Settings":
        if not self.allow_non_local and self.host not in LOOPBACK_HOSTS:
            raise ValueError("non-local host requires LLMBENCHKIT_ALLOW_NON_LOCAL=true")
        if self.database_url is None:
            path = (self.data_dir / "llm-benchkit.db").expanduser()
            self.database_url = f"sqlite:///{path}"
        return self

    @property
    def data_path(self) -> Path:
        """Absolute, expanded data directory."""
        return self.data_dir.expanduser().resolve()
