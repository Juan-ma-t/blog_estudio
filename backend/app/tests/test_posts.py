from fastapi.testclient import TestClient


def _create_category(client: TestClient, name: str = "Python") -> dict:
    resp = client.post("/api/categories", json={"name": name})
    assert resp.status_code == 201
    return resp.json()


def test_create_draft_post_generates_slug(client: TestClient) -> None:
    response = client.post(
        "/api/posts",
        json={
            "title": "Introducción a FastAPI y SQLAlchemy 2.0",
            "summary": "Guía paso a paso.",
            "content": "# Contenido en Markdown",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["slug"] == "introduccion-a-fastapi-y-sqlalchemy-2-0"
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
            "content": "Cómo acelerar consultas con índices parciales.",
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
    assert data["category_id"] == category["id"]
    assert data["category"] == {
        "id": category["id"],
        "name": "Bases de Datos",
        "slug": "bases-de-datos",
    }


def test_create_post_duplicate_slug_and_invalid_category(
    client: TestClient,
) -> None:
    first = client.post(
        "/api/posts",
        json={"title": "Mi Primer Artículo", "content": "Texto"},
    )
    assert first.status_code == 201

    dup = client.post(
        "/api/posts",
        json={"title": "Mi Primer Artículo", "content": "Otro texto"},
    )
    assert dup.status_code == 409

    bad_cat = client.post(
        "/api/posts",
        json={
            "title": "Post con categoría inexistente",
            "content": "Texto",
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
            "summary": "Funciones de orden superior",
            "content": "Detalle",
            "status": "published",
            "category_id": cat_python["id"],
        },
    )
    client.post(
        "/api/posts",
        json={
            "title": "Borrador de Asyncio",
            "summary": "Concurrencia",
            "content": "Detalle",
            "status": "draft",
            "category_id": cat_python["id"],
        },
    )
    client.post(
        "/api/posts",
        json={
            "title": "Consultas Window en SQL",
            "summary": "Analítica con PostgreSQL",
            "content": "Detalle",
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


def test_get_update_and_delete_post(client: TestClient) -> None:
    cat = _create_category(client, "Algoritmos")
    created = client.post(
        "/api/posts",
        json={
            "title": "Búsqueda Binaria",
            "content": "Complejidad O(log n)",
            "category_id": cat["id"],
        },
    ).json()
    assert created["published_at"] is None

    by_id = client.get(f"/api/posts/{created['id']}")
    assert by_id.status_code == 200
    assert by_id.json()["title"] == "Búsqueda Binaria"

    by_slug = client.get(f"/api/posts/slug/{created['slug']}")
    assert by_slug.status_code == 200
    assert by_slug.json()["id"] == created["id"]

    published = client.patch(
        f"/api/posts/{created['id']}",
        json={"status": "published", "summary": "Resumen actualizado"},
    )
    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert published.json()["published_at"] is not None
    assert published.json()["summary"] == "Resumen actualizado"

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
            "content": "Apuntes",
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
