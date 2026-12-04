"""add subscribers table

Revision ID: 0005_subscribers
Revises: 0004_auth_and_media
Create Date: 2026-12-04 06:02:00

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0005_subscribers"
down_revision: str | Sequence[str] | None = "0004_auth_and_media"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "subscribers",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column(
            "confirmed",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_subscribers"),
        sa.UniqueConstraint("email", name="uq_subscribers_email"),
    )
    op.create_index(
        "ix_subscribers_created_at",
        "subscribers",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_subscribers_created_at", table_name="subscribers")
    op.drop_table("subscribers")
