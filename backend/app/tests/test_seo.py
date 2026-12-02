import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient


def test_robots_txt_allows_site_and_blocks_api_and_admin(
    client: TestClient,
) -> None:
    response = client.get("/robots.txt")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    body = response.text
    assert "User-agent: *" in body
    assert "Allow: /" in body
    assert "Disallow: /api/" in body
    assert "Disallow: /admin/" in body
    assert "Sitemap: http://localhost:8000/sitemap.xml" in body


def test_sitemap_xml_only_includes_published_posts_and_active_categories(
    client: TestClient,
) -> None:
    cat_fisica = client.post("/api/categories", json={"name": "Física"}).json()
    cat_vacia = client.post("/api/categories", json={"name": "Vacía"}).json()

    pub = client.post(
        "/api/posts",
        json={
            "title": "Leyes de Newton",
            "excerpt": "Dinámica clásica",
            "content_md": "Contenido publicado",
            "status": "published",
            "category_id": cat_fisica["id"],
        },
    ).json()
    draft = client.post(
        "/api/posts",
        json={
            "title": "Borrador Secreto",
            "content_md": "No debe aparecer en sitemap",
            "status": "draft",
            "category_id": cat_vacia["id"],
        },
    ).json()

    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    assert "xml" in response.headers["content-type"]

    root = ET.fromstring(response.text)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [el.text for el in root.findall("sm:url/sm:loc", ns)]

    assert "http://localhost:8000/" in locs
    assert "http://localhost:8000/blog" in locs
    assert f"http://localhost:8000/blog/{pub['slug']}" in locs
    assert f"http://localhost:8000/categoria/{cat_fisica['slug']}" in locs
    assert f"http://localhost:8000/blog/{draft['slug']}" not in locs
    assert f"http://localhost:8000/categoria/{cat_vacia['slug']}" not in locs

    # Verifica que la entrada publicada incluye lastmod
    post_url_nodes = [
        url_el
        for url_el in root.findall("sm:url", ns)
        if url_el.findtext("sm:loc", default="", namespaces=ns)
        == f"http://localhost:8000/blog/{pub['slug']}"
    ]
    assert len(post_url_nodes) == 1
    assert post_url_nodes[0].findtext("sm:lastmod", namespaces=ns) is not None


def test_rss_xml_only_includes_published_posts(client: TestClient) -> None:
    cat = client.post("/api/categories", json={"name": "Programación"}).json()
    client.post(
        "/api/posts",
        json={
            "title": "Guía de Python",
            "excerpt": "Tips esenciales",
            "content_md": "Texto",
            "status": "published",
            "category_id": cat["id"],
        },
    )
    client.post(
        "/api/posts",
        json={
            "title": "Artículo en borrador",
            "content_md": "Privado",
            "status": "draft",
            "category_id": cat["id"],
        },
    )

    response = client.get("/rss.xml")
    assert response.status_code == 200
    assert "application/rss+xml" in response.headers["content-type"]

    root = ET.fromstring(response.text)
    titles = [el.text for el in root.findall("./channel/item/title")]
    assert titles == ["Guía de Python"]
    assert root.findtext("./channel/language") == "es"
