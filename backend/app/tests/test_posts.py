from fastapi.testclient import TestClient


def _create_category(client: TestClient, name: str = "Python") -> dict:
    resp = client.post("/api/categories", json={"name": name})
    assert resp.status_code == 201
    return resp.json()


def test_create_draft_post_generates_slug_and_reading_time(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/posts",
        json={
            "title": "Introducción a FastAPI y SQLAlchemy 2.0",
            "excerpt": "Guía paso a paso.",
            "content_md": "# Contenido en Markdown\n\n" + ("palabra " * 450),
            "cover_image_url": "https://cdn.example.com/fastapi.webp",
            "cover_image_alt": "Diagrama de arquitectura FastAPI",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["slug"] == "introduccion-a-fastapi-y-sqlalchemy-2-0"
    assert data["excerpt"] == "Guía paso a paso."
    assert data["cover_image_url"] == "https://cdn.example.com/fastapi.webp"
    assert data["cover_image_alt"] == "Diagrama de arquitectura FastAPI"
    assert data["reading_time_min"] == 3
    assert data["status"] == "draft"
    assert data["published_at"] is None
    assert data["category_id"] is None
    assert data["category"] is None


def test_create_published_post_sets_published_at_and_category(
    client: TestClient,
) -> None:
    category = _create_category(client, "Bases de Datos")

    response = client.post(
        "/api/posts",
        json={
            "title": "Índices en PostgreSQL",
            "content_md": "Cómo acelerar consultas con índices parciales.",
            "status": "published",
            "meta_title": "Índices en PostgreSQL | Blog de Estudios",
            "meta_description": "Guía práctica de índices B-tree y parciales.",
            "category_id": category["id"],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "published"
    assert data["published_at"] is not None
    assert data["reading_time_min"] == 1
    assert data["category_id"] == category["id"]
    assert data["category"] == {
        "id": category["id"],
        "name": "Bases de Datos",
        "slug": "bases-de-datos",
    }


def test_create_post_unique_auto_slug_duplicate_custom_slug_and_invalid_category(
    client: TestClient,
) -> None:
    first = client.post(
        "/api/posts",
        json={"title": "Mi Primer Artículo", "content_md": "Texto"},
    )
    assert first.status_code == 201
    assert first.json()["slug"] == "mi-primer-articulo"

    # Al repetir el título sin enviar slug manual, se garantiza unicidad automática
    second = client.post(
        "/api/posts",
        json={"title": "Mi Primer Artículo", "content_md": "Otro texto"},
    )
    assert second.status_code == 201
    assert second.json()["slug"] == "mi-primer-articulo-2"

    # Si se fuerza un slug manual duplicado, responde 409 Conflict
    dup_custom = client.post(
        "/api/posts",
        json={
            "title": "Otro Título",
            "slug": "mi-primer-articulo",
            "content_md": "Otro texto",
        },
    )
    assert dup_custom.status_code == 409

    bad_cat = client.post(
        "/api/posts",
        json={
            "title": "Post con categoría inexistente",
            "content_md": "Texto",
            "category_id": 9999,
        },
    )
    assert bad_cat.status_code == 404


def test_list_posts_filters_and_pagination(client: TestClient) -> None:
    cat_python = _create_category(client, "Python")
    cat_sql = _create_category(client, "SQL")

    client.post(
        "/api/posts",
        json={
            "title": "Decoradores en Python",
            "excerpt": "Funciones de orden superior",
            "content_md": "Detalle",
            "status": "published",
            "category_id": cat_python["id"],
        },
    )
    client.post(
        "/api/posts",
        json={
            "title": "Borrador de Asyncio",
            "excerpt": "Concurrencia",
            "content_md": "Detalle",
            "status": "draft",
            "category_id": cat_python["id"],
        },
    )
    client.post(
        "/api/posts",
        json={
            "title": "Consultas Window en SQL",
            "excerpt": "Analítica con PostgreSQL",
            "content_md": "Detalle",
            "status": "published",
            "category_id": cat_sql["id"],
        },
    )

    all_posts = client.get("/api/posts")
    assert all_posts.status_code == 200
    assert all_posts.json()["total"] == 3

    published = client.get("/api/posts", params={"status": "published"})
    assert published.status_code == 200
    assert published.json()["total"] == 2

    by_cat_slug = client.get("/api/posts", params={"category_slug": "sql"})
    assert by_cat_slug.status_code == 200
    assert by_cat_slug.json()["total"] == 1
    assert by_cat_slug.json()["items"][0]["slug"] == "consultas-window-en-sql"

    search = client.get("/api/posts", params={"q": "postgresql"})
    assert search.status_code == 200
    assert search.json()["total"] == 1
    assert search.json()["items"][0]["title"] == "Consultas Window en SQL"

    page = client.get("/api/posts", params={"skip": 1, "limit": 1})
    assert page.status_code == 200
    assert page.json()["total"] == 3
    assert len(page.json()["items"]) == 1


def test_get_update_publish_unpublish_and_delete_post(client: TestClient) -> None:
    cat = _create_category(client, "Algoritmos")
    created = client.post(
        "/api/posts",
        json={
            "title": "Búsqueda Binaria",
            "content_md": "Complejidad O(log n)",
            "category_id": cat["id"],
        },
    ).json()
    assert created["published_at"] is None
    assert created["reading_time_min"] == 1

    by_id = client.get(f"/api/posts/{created['id']}")
    assert by_id.status_code == 200
    assert by_id.json()["title"] == "Búsqueda Binaria"

    by_slug = client.get(f"/api/posts/slug/{created['slug']}")
    assert by_slug.status_code == 200
    assert by_slug.json()["id"] == created["id"]

    # PUT actualiza contenido y recalcula reading_time_min
    updated = client.put(
        f"/api/posts/{created['id']}",
        json={
            "excerpt": "Resumen actualizado",
            "content_md": "palabra " * 250,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["excerpt"] == "Resumen actualizado"
    assert updated.json()["reading_time_min"] == 2

    # Endpoints dedicados de publicación y despublicación
    published = client.post(f"/api/posts/{created['id']}/publish")
    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert published.json()["published_at"] is not None

    unpublished = client.post(f"/api/posts/{created['id']}/unpublish")
    assert unpublished.status_code == 200
    assert unpublished.json()["status"] == "draft"
    assert unpublished.json()["published_at"] is None

    deleted = client.delete(f"/api/posts/{created['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/posts/{created['id']}").status_code == 404


def test_delete_category_preserves_posts_with_null_category(
    client: TestClient,
) -> None:
    cat = _create_category(client, "Cálculo")
    post = client.post(
        "/api/posts",
        json={
            "title": "Derivadas Parciales",
            "content_md": "Apuntes",
            "category_id": cat["id"],
        },
    ).json()
    assert post["category_id"] == cat["id"]

    del_cat = client.delete(f"/api/categories/{cat['id']}")
    assert del_cat.status_code == 204

    fetched = client.get(f"/api/posts/{post['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["category_id"] is None
    assert fetched.json()["category"] is None
