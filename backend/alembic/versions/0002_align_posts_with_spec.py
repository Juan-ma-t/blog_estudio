"""align posts table with specification

Revision ID: 0002_align_posts
Revises: 0001_initial
Create Date: 2026-12-02 08:52:00

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0002_align_posts"
down_revision: str | Sequence[str] | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Alinea nombres de columnas con la especificación (excerpt y content_md)
    op.alter_column("posts", "summary", new_column_name="excerpt")
    op.alter_column("posts", "content", new_column_name="content_md")

    # Campos de imagen de portada (SEO / Open Graph) y tiempo estimado de lectura
    op.add_column("posts", sa.Column("cover_image_url", sa.Text(), nullable=True))
    op.add_column("posts", sa.Column("cover_image_alt", sa.Text(), nullable=True))
    op.add_column(
        "posts",
        sa.Column(
            "reading_time_min",
            sa.Integer(),
            server_default="1",
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_posts_positive_reading_time",
        "posts",
        "reading_time_min >= 1",
    )


def downgrade() -> None:
    op.drop_constraint("ck_posts_positive_reading_time", "posts", type_="check")
    op.drop_column("posts", "reading_time_min")
    op.drop_column("posts", "cover_image_alt")
    op.drop_column("posts", "cover_image_url")
    op.alter_column("posts", "content_md", new_column_name="content")
    op.alter_column("posts", "excerpt", new_column_name="summary")
