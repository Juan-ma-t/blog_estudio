from fastapi.testclient import TestClient


def test_subscribe_form_saves_without_duplicates_and_validates_email(
    anon_client: TestClient,
    client: TestClient,
) -> None:
    # 1. Correo inválido redirige con sub=invalid y no se guarda
    invalid = anon_client.post(
        "/suscribirse",
        data={"email": "no-es-un-correo", "next_url": "/"},
        follow_redirects=False,
    )
    assert invalid.status_code == 303
    assert invalid.headers["location"] == "/?sub=invalid#suscripcion"

    # 2. Correo válido se guarda normalizado en minúsculas
    ok = anon_client.post(
        "/suscribirse",
        data={"email": "  Estudiante@Ejemplo.COM ", "next_url": "/"},
        follow_redirects=False,
    )
    assert ok.status_code == 303
    assert ok.headers["location"] == "/?sub=ok#suscripcion"

    # 3. Repetir el mismo correo (con distintas mayúsculas) no crea duplicado
    dup = anon_client.post(
        "/suscribirse",
        data={"email": "estudiante@ejemplo.com", "next_url": "/"},
        follow_redirects=False,
    )
    assert dup.status_code == 303
    assert dup.headers["location"] == "/?sub=exists#suscripcion"

    # 4. Evita open redirect si next_url apunta a un dominio externo
    open_redir = anon_client.post(
        "/suscribirse",
        data={"email": "otro@ejemplo.com", "next_url": "https://malicioso.test/phish"},
        follow_redirects=False,
    )
    assert open_redir.status_code == 303
    assert open_redir.headers["location"] == "/?sub=ok#suscripcion"

    # 5. GET /api/subscribers requiere JWT (401 sin token, 200 con token)
    assert anon_client.get("/api/subscribers").status_code == 401

    admin_list = client.get("/api/subscribers")
    assert admin_list.status_code == 200
    payload = admin_list.json()
    assert payload["total"] == 2
    emails = [item["email"] for item in payload["items"]]
    assert set(emails) == {"estudiante@ejemplo.com", "otro@ejemplo.com"}
    assert all(item["confirmed"] is False for item in payload["items"])


def test_subscription_form_appears_on_home_and_article_pages(
    client: TestClient,
) -> None:
    post = client.post(
        "/api/posts",
        json={
            "title": "Introducción a Ondas",
            "excerpt": "Movimiento armónico simple",
            "content_md": "## Ecuación de onda\nContenido de prueba.",
            "status": "published",
        },
    ).json()

    home = client.get("/")
    assert home.status_code == 200
    assert 'action="/suscribirse"' in home.text
    assert 'href="/donar"' in home.text

    article = client.get(f"/blog/{post['slug']}")
    assert article.status_code == 200
    assert 'action="/suscribirse"' in article.text
    assert f'value="/blog/{post["slug"]}"' in article.text

    # Retroalimentación visible tras redirección
    feedback_page = client.get("/?sub=ok")
    assert feedback_page.status_code == 200
    assert "Tu correo quedó registrado" in feedback_page.text
