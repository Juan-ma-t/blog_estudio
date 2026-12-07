from fastapi.testclient import TestClient
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token
from app.modules.auth.models import AdminUser
from app.modules.auth.service import upsert_single_admin
from app.tests.conftest import TEST_ADMIN_EMAIL, TEST_ADMIN_PASSWORD


def test_login_success_returns_jwt_and_allows_me_endpoint(
    anon_client: TestClient,
    db_session: Session,
) -> None:
    # Verificamos que la contraseña esté almacenada como hash Argon2id y nunca en texto plano
    stored_admin = db_session.scalar(select(AdminUser).limit(1))
    assert stored_admin is not None
    assert stored_admin.password_hash.startswith("$argon2id$")
    assert TEST_ADMIN_PASSWORD not in stored_admin.password_hash

    login_resp = anon_client.post(
        "/api/auth/login",
        json={
            "email": TEST_ADMIN_EMAIL.upper(),
            "password": TEST_ADMIN_PASSWORD,
        },
    )
    assert login_resp.status_code == 200
    data = login_resp.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["expires_in"] > 0
    assert data["user"]["email"] == TEST_ADMIN_EMAIL

    me_resp = anon_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == TEST_ADMIN_EMAIL


def test_protected_api_routes_reject_unauthenticated_and_expired_tokens(
    anon_client: TestClient,
) -> None:
    protected_endpoints = [
        ("GET", "/api/auth/me"),
        ("GET", "/api/posts"),
        ("POST", "/api/posts"),
        ("GET", "/api/categories"),
        ("POST", "/api/categories"),
        ("GET", "/api/media"),
        ("POST", "/api/media"),
    ]

    for method, path in protected_endpoints:
        resp = anon_client.request(method, path)
        assert resp.status_code == 401, f"{method} {path} debería exigir JWT"

    # Token malformado -> 401
    bad_token_resp = anon_client.get(
        "/api/posts",
        headers={"Authorization": "Bearer token-invalido"},
    )
    assert bad_token_resp.status_code == 401

    # Token expirado -> 401
    expired_token, _ = create_access_token("1", expires_minutes=-5)
    expired_resp = anon_client.get(
        "/api/posts",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired_resp.status_code == 401

    # Rutas públicas siguen abiertas sin token
    assert anon_client.get("/api/health").status_code == 200
    assert anon_client.get("/").status_code == 200


def test_login_rate_limiting_blocks_repeated_failures(
    anon_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOGIN_RATE_LIMIT_ATTEMPTS", "3")
    monkeypatch.setenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "60")
    get_settings.cache_clear()
    try:
        headers = {"X-Forwarded-For": "203.0.113.42"}
        for _ in range(3):
            resp = anon_client.post(
                "/api/auth/login",
                json={"email": TEST_ADMIN_EMAIL, "password": "clave-incorrecta"},
                headers=headers,
            )
            assert resp.status_code == 401

        blocked = anon_client.post(
            "/api/auth/login",
            json={"email": TEST_ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD},
            headers=headers,
        )
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers
    finally:
        get_settings.cache_clear()


def test_upsert_single_admin_keeps_only_one_author(
    anon_client: TestClient,
    db_session: Session,
) -> None:
    _ = anon_client
    updated = upsert_single_admin(
        db_session,
        email="juanma@estudios.dev",
        password="NuevaPassword456!",
    )
    total_admins = db_session.scalar(select(func.count(AdminUser.id)))
    assert total_admins == 1
    assert updated.email == "juanma@estudios.dev"


def test_admin_can_create_writer_and_rbac_enforces_roles(
    client: TestClient,
    anon_client: TestClient,
) -> None:
    # Admin crea un nuevo escritor
    create_resp = client.post(
        "/api/auth/users",
        json={
            "name": "Ana Física",
            "email": "ana@blog.local",
            "password": "WriterPassword123!",
            "role": "writer",
        },
    )
    assert create_resp.status_code == 201
    writer = create_resp.json()
    assert writer["role"] == "writer"
    assert writer["name"] == "Ana Física"
    assert writer["is_active"] is True

    # Escritor inicia sesión y obtiene su propio JWT
    login_resp = anon_client.post(
        "/api/auth/login",
        json={"email": "ana@blog.local", "password": "WriterPassword123!"},
    )
    assert login_resp.status_code == 200
    writer_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

    # Escritor SÍ puede publicar artículos y queda como autor
    post_resp = anon_client.post(
        "/api/posts",
        headers=writer_headers,
        json={
            "title": "Artículo de Ana",
            "content_md": "Contenido escrito por Ana.",
            "status": "published",
        },
    )
    assert post_resp.status_code == 201
    post_data = post_resp.json()
    assert post_data["author"]["name"] == "Ana Física"

    public_article = anon_client.get(f"/blog/{post_data['slug']}")
    assert public_article.status_code == 200
    assert "Por Ana Física" in public_article.text
    assert 'rel="nofollow noopener noreferrer"' in public_article.text

    # Escritor NO puede gestionar usuarios, donaciones ni ver suscriptores (403)
    assert anon_client.get("/api/auth/users", headers=writer_headers).status_code == 403
    assert (
        anon_client.get("/api/donations/settings", headers=writer_headers).status_code
        == 403
    )
    assert (
        anon_client.get("/api/subscribers", headers=writer_headers).status_code == 403
    )

    # Admin desactiva al escritor -> su login falla con 403
    deact = client.put(
        f"/api/auth/users/{writer['id']}",
        json={"is_active": False},
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    blocked_login = anon_client.post(
        "/api/auth/login",
        json={"email": "ana@blog.local", "password": "WriterPassword123!"},
    )
    assert blocked_login.status_code == 403
