"""Inventory: machines, servers, models, instances (lot 01).

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-26

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "machines",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("label", sa.String(), nullable=False),
        sa.Column("chip", sa.String(), nullable=True),
        sa.Column("ram_gib", sa.Integer(), nullable=True),
        sa.Column("os", sa.String(), nullable=True),
        sa.Column("resource_group", sa.String(), nullable=False),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_machines_resource_group", "machines", ["resource_group"])

    op.create_table(
        "servers",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("machine_id", sa.String(), nullable=False),
        sa.Column("label", sa.String(), nullable=False),
        sa.Column("base_url", sa.String(), nullable=False),
        sa.Column("secret_ref", sa.String(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("health", sa.String(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("base_url"),
    )
    op.create_index("ix_servers_machine_id", "servers", ["machine_id"])

    op.create_table(
        "models",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("server_id", sa.String(), nullable=False),
        sa.Column("model_key", sa.String(), nullable=False),
        sa.Column("variant_key", sa.String(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("available", sa.Boolean(), nullable=False),
        sa.Column("selected_default", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["server_id"], ["servers.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("server_id", "model_key", "variant_key", name="uq_model_triplet"),
    )
    op.create_index("ix_models_server_id", "models", ["server_id"])
    op.create_index("ix_models_model_key", "models", ["model_key"])
    op.create_index("ix_models_available", "models", ["available"])
    op.create_index("ix_models_selected_default", "models", ["selected_default"])

    op.create_table(
        "instances",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("model_id", sa.String(), nullable=False),
        sa.Column("remote_id", sa.String(), nullable=False),
        sa.Column("config_json", sa.JSON(), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["model_id"], ["models.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("model_id", "remote_id", name="uq_instance_remote"),
    )
    op.create_index("ix_instances_model_id", "instances", ["model_id"])
    op.create_index("ix_instances_active", "instances", ["active"])


def downgrade() -> None:
    op.drop_index("ix_instances_active", table_name="instances")
    op.drop_index("ix_instances_model_id", table_name="instances")
    op.drop_table("instances")
    op.drop_index("ix_models_selected_default", table_name="models")
    op.drop_index("ix_models_available", table_name="models")
    op.drop_index("ix_models_model_key", table_name="models")
    op.drop_index("ix_models_server_id", table_name="models")
    op.drop_table("models")
    op.drop_index("ix_servers_machine_id", table_name="servers")
    op.drop_table("servers")
    op.drop_index("ix_machines_resource_group", table_name="machines")
    op.drop_table("machines")
