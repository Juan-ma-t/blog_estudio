from app.core.config import get_settings
from app.modules.donations.schemas import DonationLink


def _is_valid_http_url(url: str) -> bool:
    cleaned = url.strip()
    return cleaned.startswith("https://") or cleaned.startswith("http://")


def get_donation_links() -> list[DonationLink]:
    """Devuelve los enlaces externos de donación configurados en variables de entorno."""
    settings = get_settings()
    links: list[DonationLink] = []

    if _is_valid_http_url(settings.donation_kofi_url):
        links.append(
            DonationLink(
                platform="ko-fi",
                label="Apoyar en Ko-fi",
                description="Aporte puntual o recurrente sin comisiones de plataforma.",
                url=settings.donation_kofi_url.strip(),
            )
        )

    if _is_valid_http_url(settings.donation_buymeacoffee_url):
        links.append(
            DonationLink(
                platform="buymeacoffee",
                label="Invitar un café en Buy Me a Coffee",
                description="Apoyo rápido con tarjeta para mantener el blog activo.",
                url=settings.donation_buymeacoffee_url.strip(),
            )
        )

    return links
