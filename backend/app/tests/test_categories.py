from fastapi.testclient import TestClient


def test_create_category_generates_slug(client: TestClient) -> None:
    response = client.post(
        "/api/categories",
        json={
            "name": "Matemáticas y Física",
            "description": "Apuntes de cálculo y mecánica clásica.",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["name"] == "Matemáticas y Física"
    assert data["slug"] == "matematicas-y-fisica"
    assert data["description"] == "Apuntes de cálculo y mecánica clásica."
    assert data["created_at"] is not None
    assert data["updated_at"] is not None


def test_create_category_custom_slug(client: TestClient) -> None:
    response = client.post(
        "/api/categories",
        json={
            "name": "Programación Backend",
            "slug": "Backend Python!",
        },
    )
    assert response.status_code == 201
    assert response.json()["slug"] == "backend-python"


def test_create_category_duplicate_conflict(client: TestClient) -> None:
    first = client.post("/api/categories", json={"name": "Historia"})
    assert first.status_code == 201

    dup_name = client.post(
        "/api/categories",
        json={"name": "Historia", "slug": "historia-2"},
    )
    assert dup_name.status_code == 409

    dup_slug = client.post(
        "/api/categories",
        json={"name": "Historia Moderna", "slug": "historia"},
    )
    assert dup_slug.status_code == 409


def test_list_and_get_categories(client: TestClient) -> None:
    client.post("/api/categories", json={"name": "Química"})
    created = client.post("/api/categories", json={"name": "Álgebra"}).json()

    list_resp = client.get("/api/categories")
    assert list_resp.status_code == 200
    names = [item["name"] for item in list_resp.json()]
    assert len(names) == 2
    assert set(names) == {"Química", "Álgebra"}

    by_id = client.get(f"/api/categories/{created['id']}")
    assert by_id.status_code == 200
    assert by_id.json()["slug"] == "algebra"

    by_slug = client.get("/api/categories/slug/algebra")
    assert by_slug.status_code == 200
    assert by_slug.json()["id"] == created["id"]

    assert client.get("/api/categories/999").status_code == 404
    assert client.get("/api/categories/slug/no-existe").status_code == 404


def test_update_and_delete_category(client: TestClient) -> None:
    cat = client.post("/api/categories", json={"name": "Biología"}).json()

    updated = client.patch(
        f"/api/categories/{cat['id']}",
        json={
            "name": "Biología Celular",
            "slug": "biologia-celular",
            "description": "Resumen de organelos y mitosis.",
        },
    )
    assert updated.status_code == 200
    data = updated.json()
    assert data["name"] == "Biología Celular"
    assert data["slug"] == "biologia-celular"
    assert data["description"] == "Resumen de organelos y mitosis."

    deleted = client.delete(f"/api/categories/{cat['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/categories/{cat['id']}").status_code == 404
