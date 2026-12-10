from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class PageView(Base):
    """Registro ligero y anónimo de visitas a páginas públicas (sin cookies ni IPs en claro)."""

    __tablename__ = "page_views"
    __table_args__ = (
        Index("ix_page_views_viewed_at", "viewed_at"),
        Index("ix_page_views_post_id_viewed_at", "post_id", "viewed_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    path: Mapped[str] = mapped_column(String(255), nullable=False)
    post_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("posts.id", ondelete="SET NULL"),
        nullable=True,
    )
    visitor_hash: Mapped[str] = mapped_column(String(32), nullable=False)
    referrer_host: Mapped[str | None] = mapped_column(String(255), nullable=True)
    viewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
