"""create page_views table with RLS for privacy-friendly blog analytics

Revision ID: 0010_page_views
Revises: 0009_post_sources
Create Date: 2026-12-10 14:25:00

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0010_page_views"
down_revision: str | Sequence[str] | None = "0009_post_sources"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "page_views",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("path", sa.String(length=255), nullable=False),
        sa.Column("post_id", sa.Integer(), nullable=True),
        sa.Column("visitor_hash", sa.String(length=32), nullable=False),
        sa.Column("referrer_host", sa.String(length=255), nullable=True),
        sa.Column(
            "viewed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["post_id"], ["posts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_page_views_viewed_at", "page_views", ["viewed_at"])
    op.create_index(
        "ix_page_views_post_id_viewed_at",
        "page_views",
        ["post_id", "viewed_at"],
    )
    # Habilitar RLS para proteger la tabla en Supabase PostgREST
    op.execute("ALTER TABLE public.page_views ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_index("ix_page_views_post_id_viewed_at", table_name="page_views")
    op.drop_index("ix_page_views_viewed_at", table_name="page_views")
    op.drop_table("page_views")
