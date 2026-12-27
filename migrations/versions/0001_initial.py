"""Initial checkpoint.

Revision ID: 0001
Revises: (none)
Create Date: 2026-12-26

Lot 00 creates no business tables yet: business entities land with
their lots (machines/servers in lot 01, datasets in lot 02, ...).
This revision only establishes the migration chain on a fresh
database so that ``alembic upgrade head`` is a meaningful, testable
step from the very first lot.
"""

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
