"""add shape to videos

Revision ID: df1dc9491f85
Revises: 49035dfde0a0
Create Date: 2026-12-14 01:24:12.223534+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "df1dc9491f85"
down_revision: str | Sequence[str] | None = "49035dfde0a0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "videos",
        sa.Column(
            "shape",
            sa.Enum(
                "PORTRAIT",
                "SQUARE",
                "LANDSCAPE",
                name="video_shape",
                native_enum=False,
                length=32,
            ),
            nullable=True,
        ),
    )
    # Videos downloaded before this column, and any ready one: fill it from
    # their size (portrait without one), by the rule of VideoShape.of as it
    # stands now. A copy on purpose: a migration must not change when the
    # app's code does.
    op.execute(
        """
        UPDATE videos
        SET shape = CASE
            WHEN source_height > 0 AND source_width * 10 > source_height * 11
                THEN 'LANDSCAPE'
            WHEN source_height > 0 AND source_width * 10 >= source_height * 9
                THEN 'SQUARE'
            ELSE 'PORTRAIT'
        END
        WHERE source_raw IS NOT NULL OR status = 'READY'
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("videos", "shape")
