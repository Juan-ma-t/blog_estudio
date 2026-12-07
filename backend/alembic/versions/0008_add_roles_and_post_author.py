"""add user roles, name, is_active and post author_id

Revision ID: 0008_user_roles_authors
Revises: 0007_donation_settings
Create Date: 2026-12-07 06:56:00

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0008_user_roles_authors"
down_revision: str | Sequence[str] | None = "0007_donation_settings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "admin_users",
        sa.Column("name", sa.Text(), server_default="Autor", nullable=False),
    )
    op.add_column(
        "admin_users",
        sa.Column("role", sa.Text(), server_default="admin", nullable=False),
    )
    op.add_column(
        "admin_users",
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_admin_users_valid_role",
        "admin_users",
        "role IN ('admin', 'writer')",
    )

    op.add_column(
        "posts",
        sa.Column("author_id", sa.BigInteger(), nullable=True),
    )
    op.create_foreign_key(
        "fk_posts_author_id_admin_users",
        "posts",
        "admin_users",
        ["author_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_posts_author_id", "posts", ["author_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_posts_author_id", table_name="posts")
    op.drop_constraint(
        "fk_posts_author_id_admin_users",
        "posts",
        type_="foreignkey",
    )
    op.drop_column("posts", "author_id")

    op.drop_constraint("ck_admin_users_valid_role", "admin_users", type_="check")
    op.drop_column("admin_users", "is_active")
    op.drop_column("admin_users", "role")
    op.drop_column("admin_users", "name")
