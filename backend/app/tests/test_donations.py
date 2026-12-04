from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings


def test_donate_page_without_links_and_with_configured_links(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DONATION_KOFI_URL", "")
    monkeypatch.setenv("DONATION_BUYMEACOFFEE_URL", "")
    get_settings.cache_clear()
    try:
        resp_empty = client.get("/donar")
        assert resp_empty.status_code == 200
        assert resp_empty.text.count("<h1") == 1
        assert '<link rel="canonical" href="http://localhost:8000/donar">' in resp_empty.text
        assert "BreadcrumbList" in resp_empty.text
        assert "próximamente" in resp_empty.text.lower() or "pronto" in resp_empty.text.lower()

        monkeypatch.setenv("DONATION_KOFI_URL", "https://ko-fi.com/juanma")
        monkeypatch.setenv(
            "DONATION_BUYMEACOFFEE_URL",
            "https://buymeacoffee.com/juanma",
        )
        get_settings.cache_clear()

        resp_links = client.get("/donar")
        assert resp_links.status_code == 200
        assert 'href="https://ko-fi.com/juanma"' in resp_links.text
        assert 'href="https://buymeacoffee.com/juanma"' in resp_links.text
        assert 'rel="noopener noreferrer"' in resp_links.text

        # También aparece /donar en sitemap.xml
        sitemap = client.get("/sitemap.xml")
        assert sitemap.status_code == 200
        assert "http://localhost:8000/donar" in sitemap.text
    finally:
        get_settings.cache_clear()
