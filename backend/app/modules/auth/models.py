from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Identity, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.modules.posts.models import Post


class UserRole(str, Enum):
    ADMIN = "admin"
    WRITER = "writer"


class AdminUser(TimestampMixin, Base):
    """Usuarios autorizados del panel (administradores y escritores)."""

    __tablename__ = "admin_users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('admin', 'writer')",
            name="valid_role",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="Autor",
        server_default="Autor",
    )
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=UserRole.ADMIN.value,
        server_default=UserRole.ADMIN.value,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    posts: Mapped[list[Post]] = relationship(
        back_populates="author",
        passive_deletes=True,
    )
