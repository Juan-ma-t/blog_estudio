"""add donation_settings singleton table with RLS

Revision ID: 0007_donation_settings
Revises: 0006_enable_rls
Create Date: 2026-12-07 06:33:00

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0007_donation_settings"
down_revision: str | Sequence[str] | None = "0006_enable_rls"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "donation_settings",
        sa.Column("id", sa.SmallInteger(), nullable=False),
        sa.Column(
            "enabled",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("kofi_url", sa.Text(), nullable=True),
        sa.Column("buymeacoffee_url", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("id = 1", name="ck_donation_settings_singleton_row"),
        sa.PrimaryKeyConstraint("id", name="pk_donation_settings"),
    )
    # Protegemos también la nueva tabla con RLS en Supabase
    op.execute('ALTER TABLE "donation_settings" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    op.drop_table("donation_settings")
