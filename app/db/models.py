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
