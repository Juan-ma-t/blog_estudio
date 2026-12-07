"""enable row level security on all public tables for Supabase safety

Revision ID: 0006_enable_rls
Revises: 0005_subscribers
Create Date: 2026-12-07 05:00:00

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0006_enable_rls"
down_revision: str | Sequence[str] | None = "0005_subscribers"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLES: tuple[str, ...] = (
    "categories",
    "posts",
    "post_slug_redirects",
    "admin_users",
    "media",
    "subscribers",
)


def upgrade() -> None:
    # Activa RLS en todas las tablas del esquema público: en Supabase esto bloquea
    # el acceso directo por la Data API pública (rol anon/authenticated) mientras
    # FastAPI sigue operando con su conexión SQLAlchemy del servidor.
    for table in _TABLES:
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')


def downgrade() -> None:
    for table in reversed(_TABLES):
        op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY')
