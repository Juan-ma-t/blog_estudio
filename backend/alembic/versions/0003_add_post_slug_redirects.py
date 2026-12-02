"""add post_slug_redirects table for 301 SEO redirects

Revision ID: 0003_slug_redirects
Revises: 0002_align_posts
Create Date: 2026-12-02 10:48:00

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0003_slug_redirects"
down_revision: str | Sequence[str] | None = "0002_align_posts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "post_slug_redirects",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("old_slug", sa.Text(), nullable=False),
        sa.Column("post_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["post_id"],
            ["posts.id"],
            name="fk_post_slug_redirects_post_id_posts",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_post_slug_redirects"),
        sa.UniqueConstraint("old_slug", name="uq_post_slug_redirects_old_slug"),
    )
    op.create_index(
        "ix_post_slug_redirects_post_id",
        "post_slug_redirects",
        ["post_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_post_slug_redirects_post_id", table_name="post_slug_redirects")
    op.drop_table("post_slug_redirects")
