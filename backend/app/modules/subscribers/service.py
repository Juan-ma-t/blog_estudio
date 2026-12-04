from __future__ import annotations

import re
from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.subscribers.models import Subscriber

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class EmailDeliveryProvider(Protocol):
    """Interfaz preparada para conectar un proveedor de correo en una fase futura."""

    def send_confirmation(self, email: str) -> None: ...


class NoOpEmailProvider:
    """Implementación por defecto (Fase 5): guarda el correo sin enviar emails todavía."""

    def send_confirmation(self, email: str) -> None:
        _ = email


default_email_provider: EmailDeliveryProvider = NoOpEmailProvider()


def normalize_and_validate_email(raw_email: str) -> str:
    """Normaliza a minúsculas y valida formato básico del correo electrónico."""
    cleaned = raw_email.strip().lower()
    if not cleaned or len(cleaned) > 254 or not _EMAIL_RE.match(cleaned):
        raise ValueError("El correo electrónico no tiene un formato válido.")
    return cleaned


def register_subscriber(
    db: Session,
    raw_email: str,
    *,
    email_provider: EmailDeliveryProvider = default_email_provider,
) -> tuple[Subscriber, bool]:
    """Registra un correo evitando duplicados. Devuelve (subscriber, fue_creado)."""
    email = normalize_and_validate_email(raw_email)

    existing = db.scalar(select(Subscriber).where(Subscriber.email == email))
    if existing is not None:
        return existing, False

    subscriber = Subscriber(email=email, confirmed=False)
    db.add(subscriber)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(select(Subscriber).where(Subscriber.email == email))
        if existing is not None:
            return existing, False
        raise

    db.refresh(subscriber)
    # Punto de extensión futuro (actualmente NoOp: no envía correos)
    email_provider.send_confirmation(subscriber.email)
    return subscriber, True


def list_subscribers(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 50,
) -> tuple[list[Subscriber], int]:
    """Lista suscriptores ordenados del más reciente al más antiguo."""
    total = db.scalar(select(func.count(Subscriber.id))) or 0
    stmt = (
        select(Subscriber)
        .order_by(Subscriber.created_at.desc(), Subscriber.id.desc())
        .offset(skip)
        .limit(limit)
    )
    items = list(db.scalars(stmt).all())
    return items, total
