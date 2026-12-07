from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings


def test_donations_hidden_by_default_and_configurable_via_admin_api(
    anon_client: TestClient,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DONATION_KOFI_URL", "")
    monkeypatch.setenv("DONATION_BUYMEACOFFEE_URL", "")
    get_settings.cache_clear()
    try:
        # 1. Por defecto, donaciones está desactivado: se oculta del inicio, sitemap y /donar -> 404
        assert anon_client.get("/api/donations/settings").status_code == 401
        assert anon_client.get("/donar").status_code == 404

        home_hidden = client.get("/")
        assert home_hidden.status_code == 200
        assert 'href="/donar"' not in home_hidden.text
        assert "Apoyar el proyecto" not in home_hidden.text

        sitemap_hidden = client.get("/sitemap.xml")
        assert "http://localhost:8000/donar" not in sitemap_hidden.text

        # 2. Desde el panel admin (con JWT) se puede leer y activar la configuración
        initial = client.get("/api/donations/settings")
        assert initial.status_code == 200
        assert initial.json()["enabled"] is False

        # Validación de URL inválida
        bad = client.put(
            "/api/donations/settings",
            json={"enabled": True, "kofi_url": "javascript:alert(1)"},
        )
        assert bad.status_code == 422

        # Activamos donaciones con enlaces y texto personalizado
        updated = client.put(
            "/api/donations/settings",
            json={
                "enabled": True,
                "kofi_url": "https://ko-fi.com/juanma",
                "buymeacoffee_url": "https://buymeacoffee.com/juanma",
                "description": "Gracias por apoyar mis apuntes de estudio.",
            },
        )
        assert updated.status_code == 200
        assert updated.json()["enabled"] is True

        # 3. Ahora aparece en inicio, /donar y /sitemap.xml
        home_visible = client.get("/")
        assert 'href="/donar"' in home_visible.text
        assert "Apoyar el proyecto" in home_visible.text

        donate_resp = client.get("/donar")
        assert donate_resp.status_code == 200
        assert donate_resp.text.count("<h1") == 1
        assert "Gracias por apoyar mis apuntes de estudio." in donate_resp.text
        assert 'href="https://ko-fi.com/juanma"' in donate_resp.text
        assert 'href="https://buymeacoffee.com/juanma"' in donate_resp.text

        sitemap_visible = client.get("/sitemap.xml")
        assert "http://localhost:8000/donar" in sitemap_visible.text

        # 4. Al volver a desactivarlo desde el panel, desaparece de nuevo
        disabled = client.put(
            "/api/donations/settings",
            json={
                "enabled": False,
                "kofi_url": "https://ko-fi.com/juanma",
            },
        )
        assert disabled.status_code == 200
        assert disabled.json()["enabled"] is False
        assert client.get("/donar").status_code == 404
        assert 'href="/donar"' not in client.get("/").text
    finally:
        get_settings.cache_clear()
