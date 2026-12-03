"""add uploader id to videos

Revision ID: e64c3dd974fa
Revises: eebfe957cba9
Create Date: 2026-12-03 15:01:25.000000+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e64c3dd974fa"
down_revision: str | Sequence[str] | None = "eebfe957cba9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("videos", sa.Column("source_uploader_id", sa.Text(), nullable=True))
    op.create_index(
        "ix_videos_uploader", "videos", ["source", "source_uploader_id"], unique=False
    )
    # Videos downloaded before this column have yt-dlp's fields in source_raw:
    # fill it from there, by the downloader's rule (channel_id, else
    # uploader_id; an empty one counts as missing).
    op.execute(
        """
        UPDATE videos
        SET source_uploader_id = coalesce(
            nullif(source_raw ->> 'channel_id', ''),
            nullif(source_raw ->> 'uploader_id', '')
        )
        WHERE source_raw IS NOT NULL
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_videos_uploader", table_name="videos")
    op.drop_column("videos", "source_uploader_id")
