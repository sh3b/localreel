"""add tags to videos

Revision ID: a7e3921a129d
Revises: e64c3dd974fa
Create Date: 2026-12-05 01:52:03.304703+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a7e3921a129d"
down_revision: str | Sequence[str] | None = "e64c3dd974fa"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "videos", sa.Column("source_tags", postgresql.ARRAY(sa.Text()), nullable=True)
    )
    op.add_column(
        "videos",
        sa.Column(
            "tags", postgresql.ARRAY(sa.Text()), server_default="{}", nullable=False
        ),
    )
    op.create_index(
        "ix_videos_tags", "videos", ["tags"], unique=False, postgresql_using="gin"
    )
    # Videos downloaded before this column have yt-dlp's fields in source_raw:
    # fill it from there, by the downloader's rule (its text tags, or none).
    op.execute(
        """
        UPDATE videos
        SET source_tags = CASE
            WHEN jsonb_typeof(source_raw -> 'tags') = 'array'
            THEN ARRAY(
                SELECT tag #>> '{}'
                FROM jsonb_array_elements(source_raw -> 'tags') AS tag
                WHERE jsonb_typeof(tag) = 'string'
            )
            ELSE '{}'
        END
        WHERE source_raw IS NOT NULL
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_videos_tags", table_name="videos", postgresql_using="gin")
    op.drop_column("videos", "tags")
    op.drop_column("videos", "source_tags")
