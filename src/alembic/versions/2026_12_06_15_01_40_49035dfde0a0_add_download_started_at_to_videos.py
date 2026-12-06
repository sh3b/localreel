"""add download_started_at to videos

Revision ID: 49035dfde0a0
Revises: a7e3921a129d
Create Date: 2026-12-06 15:01:40.891175+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "49035dfde0a0"
down_revision: str | Sequence[str] | None = "a7e3921a129d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "videos",
        sa.Column("download_started_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("videos", "download_started_at")
