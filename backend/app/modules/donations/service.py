from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.donations.models import DonationSettings
from app.modules.donations.schemas import (
    DonationLink,
    DonationSettingsRead,
    DonationSettingsUpdate,
)

_SINGLETON_ID = 1


def _is_valid_http_url(url: str | None) -> bool:
    if not url:
        return False
    cleaned = url.strip()
    return cleaned.startswith("https://") or cleaned.startswith("http://")


def get_donation_settings(db: Session) -> DonationSettingsRead:
    """Devuelve la configuración de donaciones (BD primero; si no existe, respaldo .env).

    Por defecto `enabled=False` si no hay configuración guardada ni enlaces en `.env`,
    de modo que el banner y la ruta `/donar` permanezcan ocultos hasta que el autor los active.
    """
    row = db.get(DonationSettings, _SINGLETON_ID)
    if row is not None:
        return DonationSettingsRead.model_validate(row)

    settings = get_settings()
    kofi = settings.donation_kofi_url.strip() or None
    bmac = settings.donation_buymeacoffee_url.strip() or None
    has_env_links = _is_valid_http_url(kofi) or _is_valid_http_url(bmac)
    return DonationSettingsRead(
        enabled=has_env_links,
        kofi_url=kofi if _is_valid_http_url(kofi) else None,
        buymeacoffee_url=bmac if _is_valid_http_url(bmac) else None,
        description=None,
        updated_at=None,
    )


def update_donation_settings(
    db: Session,
    payload: DonationSettingsUpdate,
) -> DonationSettingsRead:
    """Crea o actualiza el registro único de configuración de donaciones."""
    row = db.get(DonationSettings, _SINGLETON_ID)
    if row is None:
        row = DonationSettings(
            id=_SINGLETON_ID,
            enabled=payload.enabled,
            kofi_url=payload.kofi_url,
            buymeacoffee_url=payload.buymeacoffee_url,
            description=payload.description,
        )
        db.add(row)
    else:
        row.enabled = payload.enabled
        row.kofi_url = payload.kofi_url
        row.buymeacoffee_url = payload.buymeacoffee_url
        row.description = payload.description

    db.commit()
    db.refresh(row)
    return DonationSettingsRead.model_validate(row)


def is_donations_enabled(db: Session) -> bool:
    return get_donation_settings(db).enabled


def build_donation_links(config: DonationSettingsRead) -> list[DonationLink]:
    """Construye la lista de botones externos a partir de la configuración activa."""
    links: list[DonationLink] = []

    if _is_valid_http_url(config.kofi_url):
        links.append(
            DonationLink(
                platform="ko-fi",
                label="Apoyar en Ko-fi",
                description="Aporte puntual o recurrente sin comisiones de plataforma.",
                url=config.kofi_url.strip(),  # type: ignore[union-attr]
            )
        )

    if _is_valid_http_url(config.buymeacoffee_url):
        links.append(
            DonationLink(
                platform="buymeacoffee",
                label="Invitar un café en Buy Me a Coffee",
                description="Apoyo rápido con tarjeta para mantener el blog activo.",
                url=config.buymeacoffee_url.strip(),  # type: ignore[union-attr]
            )
        )

    return links
