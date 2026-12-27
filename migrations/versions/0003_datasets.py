"""Datasets and benchmarks: drafts, versions, cases (lot 02).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-27

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "datasets",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("tags_json", sa.JSON(), nullable=False),
        sa.Column("provenance_json", sa.JSON(), nullable=True),
        sa.Column("draft_cases_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_datasets_slug", "datasets", ["slug"])

    op.create_table(
        "dataset_versions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("dataset_id", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("content_hash", sa.String(), nullable=False),
        sa.Column("case_count", sa.Integer(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("tags_json", sa.JSON(), nullable=False),
        sa.Column("provenance_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_id", "version", name="uq_dataset_version"),
        sa.UniqueConstraint("dataset_id", "content_hash", name="uq_dataset_content"),
    )
    op.create_index("ix_dataset_versions_dataset_id", "dataset_versions", ["dataset_id"])
    op.create_index("ix_dataset_versions_version", "dataset_versions", ["version"])
    op.create_index("ix_dataset_versions_content_hash", "dataset_versions", ["content_hash"])

    op.create_table(
        "cases",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("dataset_version_id", sa.String(), nullable=False),
        sa.Column("external_id", sa.String(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("input", sa.String(), nullable=False),
        sa.Column("expected_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["dataset_version_id"], ["dataset_versions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_version_id", "external_id", name="uq_case_external"),
    )
    op.create_index("ix_cases_dataset_version_id", "cases", ["dataset_version_id"])

    op.create_table(
        "benchmarks",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("system_prompt", sa.String(), nullable=False),
        sa.Column("output_format", sa.String(), nullable=False),
        sa.Column("output_schema_json", sa.JSON(), nullable=True),
        sa.Column("rules_json", sa.JSON(), nullable=False),
        sa.Column("pass_threshold", sa.Float(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("tags_json", sa.JSON(), nullable=False),
        sa.Column("provenance_json", sa.JSON(), nullable=True),
        sa.Column("dataset_version_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["dataset_version_id"], ["dataset_versions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_benchmarks_slug", "benchmarks", ["slug"])
    op.create_index("ix_benchmarks_dataset_version_id", "benchmarks", ["dataset_version_id"])

    op.create_table(
        "benchmark_versions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("benchmark_id", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("dataset_version_id", sa.String(), nullable=False),
        sa.Column("content_hash", sa.String(), nullable=False),
        sa.Column("package_hash", sa.String(), nullable=False),
        sa.Column("evaluator_version", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("system_prompt", sa.String(), nullable=False),
        sa.Column("output_format", sa.String(), nullable=False),
        sa.Column("output_schema_json", sa.JSON(), nullable=True),
        sa.Column("rules_json", sa.JSON(), nullable=False),
        sa.Column("pass_threshold", sa.Float(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("tags_json", sa.JSON(), nullable=False),
        sa.Column("provenance_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["benchmark_id"], ["benchmarks.id"]),
        sa.ForeignKeyConstraint(["dataset_version_id"], ["dataset_versions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("benchmark_id", "version", name="uq_benchmark_version"),
        sa.UniqueConstraint("benchmark_id", "content_hash", name="uq_benchmark_content"),
    )
    op.create_index("ix_benchmark_versions_benchmark_id", "benchmark_versions", ["benchmark_id"])
    op.create_index("ix_benchmark_versions_version", "benchmark_versions", ["version"])
    op.create_index(
        "ix_benchmark_versions_dataset_version_id", "benchmark_versions", ["dataset_version_id"]
    )
    op.create_index("ix_benchmark_versions_content_hash", "benchmark_versions", ["content_hash"])


def downgrade() -> None:
    op.drop_index("ix_benchmark_versions_content_hash", table_name="benchmark_versions")
    op.drop_index("ix_benchmark_versions_dataset_version_id", table_name="benchmark_versions")
    op.drop_index("ix_benchmark_versions_version", table_name="benchmark_versions")
    op.drop_index("ix_benchmark_versions_benchmark_id", table_name="benchmark_versions")
    op.drop_table("benchmark_versions")
    op.drop_index("ix_benchmarks_dataset_version_id", table_name="benchmarks")
    op.drop_index("ix_benchmarks_slug", table_name="benchmarks")
    op.drop_table("benchmarks")
    op.drop_index("ix_cases_dataset_version_id", table_name="cases")
    op.drop_table("cases")
    op.drop_index("ix_dataset_versions_content_hash", table_name="dataset_versions")
    op.drop_index("ix_dataset_versions_version", table_name="dataset_versions")
    op.drop_index("ix_dataset_versions_dataset_id", table_name="dataset_versions")
    op.drop_table("dataset_versions")
    op.drop_index("ix_datasets_slug", table_name="datasets")
    op.drop_table("datasets")
