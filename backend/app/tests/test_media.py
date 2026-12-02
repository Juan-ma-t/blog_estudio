import io
from pathlib import Path

from fastapi.testclient import TestClient
import httpx
from PIL import Image
import pytest

from app.core.config import get_settings
from app.modules.media import service as media_service


def _make_image_bytes(
    fmt: str,
    *,
    size: tuple[int, int] = (320, 180),
    mode: str = "RGB",
) -> bytes:
    img = Image.new(mode, size, color=(30, 100, 200))
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def test_upload_png_converts_to_webp_lists_and_deletes_locally(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SUPABASE_URL", "")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "")
    get_settings.cache_clear()
    monkeypatch.setattr(media_service, "LOCAL_UPLOADS_DIR", tmp_path)

    try:
        png_bytes = _make_image_bytes("PNG", size=(400, 220), mode="RGBA")
        upload_resp = client.post(
            "/api/media",
            files={"file": ("diagrama.png", png_bytes, "image/png")},
            data={"alt_text": "Diagrama de fuerzas"},
        )
        assert upload_resp.status_code == 201
        data = upload_resp.json()
        assert data["url"].startswith("http://localhost:8000/uploads/")
        assert data["url"].endswith(".webp")
        assert data["width"] == 400
        assert data["height"] == 220
        assert data["alt_text"] == "Diagrama de fuerzas"
        assert data["markdown"] == f"![Diagrama de fuerzas]({data['url']})"

        # Comprobamos que el archivo guardado en disco sea realmente un WebP válido
        saved_files = list(tmp_path.rglob("*.webp"))
        assert len(saved_files) == 1
        with Image.open(saved_files[0]) as saved_img:
            assert saved_img.format == "WEBP"
            assert saved_img.size == (400, 220)

        # Listado de la biblioteca
        list_resp = client.get("/api/media")
        assert list_resp.status_code == 200
        assert list_resp.json()["total"] == 1
        assert list_resp.json()["items"][0]["id"] == data["id"]

        # Borrado elimina registro y archivo local
        del_resp = client.delete(f"/api/media/{data['id']}")
        assert del_resp.status_code == 204
        assert list(tmp_path.rglob("*.webp")) == []
        assert client.get("/api/media").json()["total"] == 0
    finally:
        get_settings.cache_clear()


def test_upload_jpg_and_reject_invalid_formats_or_oversized(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SUPABASE_URL", "")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "")
    monkeypatch.setenv("MEDIA_MAX_SIZE_MB", "1")
    get_settings.cache_clear()
    monkeypatch.setattr(media_service, "LOCAL_UPLOADS_DIR", tmp_path)

    try:
        # JPG válido -> se convierte a WebP
        jpg_bytes = _make_image_bytes("JPEG", size=(200, 150))
        ok_resp = client.post(
            "/api/media",
            files={"file": ("foto.jpg", jpg_bytes, "image/jpeg")},
        )
        assert ok_resp.status_code == 201
        assert ok_resp.json()["url"].endswith(".webp")

        # Archivo falso con extensión .jpg pero contenido texto -> 400
        fake_resp = client.post(
            "/api/media",
            files={"file": ("falso.jpg", b"no soy una imagen", "image/jpeg")},
        )
        assert fake_resp.status_code == 400

        # Formato GIF no permitido -> 400
        gif_bytes = _make_image_bytes("GIF", size=(64, 64), mode="P")
        gif_resp = client.post(
            "/api/media",
            files={"file": ("anim.gif", gif_bytes, "image/gif")},
        )
        assert gif_resp.status_code == 400

        # Archivo mayor al máximo configurado (1 MB) -> 413
        huge_bytes = b"\x00" * (1024 * 1024 + 10)
        huge_resp = client.post(
            "/api/media",
            files={"file": ("gigante.png", huge_bytes, "image/png")},
        )
        assert huge_resp.status_code == 413
    finally:
        get_settings.cache_clear()


def test_upload_and_delete_uses_supabase_storage_when_configured(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://demo-proj.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "sb_secret_test_key")
    monkeypatch.setenv("SUPABASE_STORAGE_BUCKET", "blog-media")
    get_settings.cache_clear()

    captured_calls: list[dict[str, object]] = []

    def fake_post(url: str, *, content: bytes, headers: dict, timeout: float) -> httpx.Response:
        captured_calls.append(
            {
                "method": "POST",
                "url": url,
                "content": content,
                "headers": headers,
                "timeout": timeout,
            }
        )
        return httpx.Response(status_code=200, json={"Key": "ok"})

    def fake_delete(url: str, *, headers: dict, timeout: float) -> httpx.Response:
        captured_calls.append(
            {"method": "DELETE", "url": url, "headers": headers, "timeout": timeout}
        )
        return httpx.Response(status_code=200, json={"message": "deleted"})

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(httpx, "delete", fake_delete)

    try:
        png_bytes = _make_image_bytes("PNG", size=(240, 120))
        resp = client.post(
            "/api/media",
            files={"file": ("portada.png", png_bytes, "image/png")},
            data={"alt_text": "Portada"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["url"].startswith(
            "https://demo-proj.supabase.co/storage/v1/object/public/blog-media/"
        )
        assert data["url"].endswith(".webp")

        assert len(captured_calls) == 1
        post_call = captured_calls[0]
        assert post_call["method"] == "POST"
        assert str(post_call["url"]).startswith(
            "https://demo-proj.supabase.co/storage/v1/object/blog-media/"
        )
        assert post_call["headers"]["Content-Type"] == "image/webp"
        assert post_call["headers"]["Authorization"] == "Bearer sb_secret_test_key"

        # Verificamos que los bytes enviados a Supabase son WebP reales
        with Image.open(io.BytesIO(post_call["content"])) as sent_img:
            assert sent_img.format == "WEBP"

        del_resp = client.delete(f"/api/media/{data['id']}")
        assert del_resp.status_code == 204
        assert len(captured_calls) == 2
        assert captured_calls[1]["method"] == "DELETE"
    finally:
        get_settings.cache_clear()
