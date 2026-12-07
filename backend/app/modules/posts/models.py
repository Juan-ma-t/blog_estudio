from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.modules.auth.models import AdminUser
    from app.modules.categories.models import Category


class PostStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class Post(TimestampMixin, Base):
    __tablename__ = "posts"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'published', 'archived')",
            name="valid_status",
        ),
        CheckConstraint(
            "reading_time_min >= 1",
            name="positive_reading_time",
        ),
        Index("ix_posts_category_id", "category_id"),
        Index("ix_posts_author_id", "author_id"),
        Index(
            "ix_posts_published_at",
            "published_at",
            postgresql_where=text("status = 'published'"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    slug: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_md: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default="",
    )
    cover_image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    cover_image_alt: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default=PostStatus.DRAFT.value,
        server_default=PostStatus.DRAFT.value,
    )
    reading_time_min: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )
    meta_title: Mapped[str | None] = mapped_column(Text, nullable=True)
    meta_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sources: Mapped[list[dict[str, str | None]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    category_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    author_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("admin_users.id", ondelete="SET NULL"),
        nullable=True,
    )

    category: Mapped[Category | None] = relationship(back_populates="posts")
    author: Mapped[AdminUser | None] = relationship(back_populates="posts")
    slug_redirects: Mapped[list[PostSlugRedirect]] = relationship(
        back_populates="post",
        passive_deletes=True,
    )

    @property
    def author_display_name(self) -> str:
        """Nombre público del autor del artículo (con respaldo si es un post previo)."""
        if self.author is not None and self.author.name.strip():
            return self.author.name.strip()
        return "Juanma"

    @property
    def effective_meta_title(self) -> str:
        """Devuelve meta_title personalizado o el título del artículo como respaldo SEO."""
        return (self.meta_title or self.title).strip()

    @property
    def effective_meta_description(self) -> str:
        """Devuelve meta_description personalizada o el resumen (excerpt) como respaldo SEO."""
        return (self.meta_description or self.excerpt or "").strip()


class PostSlugRedirect(Base):
    """Guarda slugs anteriores de un artículo para responder con HTTP 301 al nuevo slug."""

    __tablename__ = "post_slug_redirects"
    __table_args__ = (Index("ix_post_slug_redirects_post_id", "post_id"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    old_slug: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    post_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    post: Mapped[Post] = relationship(back_populates="slug_redirects")
