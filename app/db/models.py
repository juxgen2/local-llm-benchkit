"""ORM models for lot 01: machines, servers, models and instances."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _utc_now() -> datetime:
    return datetime.now(UTC)


def new_id() -> str:
    return uuid.uuid4().hex


class Machine(Base):
    __tablename__ = "machines"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    label: Mapped[str] = mapped_column(String, nullable=False)
    chip: Mapped[str | None] = mapped_column(String, nullable=True)
    ram_gib: Mapped[int | None] = mapped_column(Integer, nullable=True)
    os: Mapped[str | None] = mapped_column(String, nullable=True)
    resource_group: Mapped[str] = mapped_column(String, nullable=False, index=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now
    )


class Server(Base):
    __tablename__ = "servers"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    machine_id: Mapped[str] = mapped_column(
        String, ForeignKey("machines.id"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String, nullable=False)
    base_url: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    secret_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    health: Mapped[str] = mapped_column(String, nullable=False, default="unknown")
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now
    )


class Model(Base):
    __tablename__ = "models"
    __table_args__ = (
        UniqueConstraint("server_id", "model_key", "variant_key", name="uq_model_triplet"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    server_id: Mapped[str] = mapped_column(
        String, ForeignKey("servers.id"), nullable=False, index=True
    )
    model_key: Mapped[str] = mapped_column(String, nullable=False, index=True)
    variant_key: Mapped[str] = mapped_column(String, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    selected_default: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now
    )


class Instance(Base):
    __tablename__ = "instances"
    __table_args__ = (UniqueConstraint("model_id", "remote_id", name="uq_instance_remote"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    model_id: Mapped[str] = mapped_column(
        String, ForeignKey("models.id"), nullable=False, index=True
    )
    remote_id: Mapped[str] = mapped_column(String, nullable=False)
    config_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)


class Dataset(Base):
    """Mutable draft identity for a dataset (lot 02)."""

    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    slug: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    tags_json: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    provenance_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    draft_cases_json: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now
    )


class DatasetVersion(Base):
    """Immutable published snapshot of a dataset."""

    __tablename__ = "dataset_versions"
    __table_args__ = (
        UniqueConstraint("dataset_id", "version", name="uq_dataset_version"),
        UniqueConstraint("dataset_id", "content_hash", name="uq_dataset_content"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    dataset_id: Mapped[str] = mapped_column(
        String, ForeignKey("datasets.id"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    content_hash: Mapped[str] = mapped_column(String, nullable=False, index=True)
    case_count: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    tags_json: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    provenance_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)


class Case(Base):
    __tablename__ = "cases"
    __table_args__ = (
        UniqueConstraint("dataset_version_id", "external_id", name="uq_case_external"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    dataset_version_id: Mapped[str] = mapped_column(
        String, ForeignKey("dataset_versions.id"), nullable=False, index=True
    )
    external_id: Mapped[str] = mapped_column(String, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    input: Mapped[str] = mapped_column(String, nullable=False)
    expected_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)


class Benchmark(Base):
    """Mutable draft identity for a benchmark (lot 02)."""

    __tablename__ = "benchmarks"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    slug: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False, default="task")
    system_prompt: Mapped[str] = mapped_column(String, nullable=False, default="")
    output_format: Mapped[str] = mapped_column(String, nullable=False, default="text")
    output_schema_json: Mapped[Any] = mapped_column(JSON, nullable=True)
    rules_json: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    pass_threshold: Mapped[float] = mapped_column(nullable=False, default=1.0)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    tags_json: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    provenance_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    dataset_version_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("dataset_versions.id"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now
    )


class BenchmarkVersion(Base):
    """Immutable published snapshot of a benchmark."""

    __tablename__ = "benchmark_versions"
    __table_args__ = (
        UniqueConstraint("benchmark_id", "version", name="uq_benchmark_version"),
        UniqueConstraint("benchmark_id", "content_hash", name="uq_benchmark_content"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    benchmark_id: Mapped[str] = mapped_column(
        String, ForeignKey("benchmarks.id"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    dataset_version_id: Mapped[str] = mapped_column(
        String, ForeignKey("dataset_versions.id"), nullable=False, index=True
    )
    content_hash: Mapped[str] = mapped_column(String, nullable=False, index=True)
    package_hash: Mapped[str] = mapped_column(String, nullable=False, index=True)
    evaluator_version: Mapped[str] = mapped_column(String, nullable=False)
    kind: Mapped[str] = mapped_column(String, nullable=False)
    system_prompt: Mapped[str] = mapped_column(String, nullable=False)
    output_format: Mapped[str] = mapped_column(String, nullable=False)
    output_schema_json: Mapped[Any] = mapped_column(JSON, nullable=True)
    rules_json: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    pass_threshold: Mapped[float] = mapped_column(nullable=False)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    tags_json: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    provenance_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
