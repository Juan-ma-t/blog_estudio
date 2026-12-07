import json
import re

from fastapi.testclient import TestClient
import pytest

from app.core.config import get_settings


def _extract_json_ld_blocks(html_text: str) -> list[dict]:
    matches = re.findall(
        r'<script type="application/ld\+json">(.*?)</script>',
        html_text,
        flags=re.DOTALL,
    )
    return [json.loads(block) for block in matches]


def test_home_and_blog_list_render_only_published_posts(
    client: TestClient,
) -> None:
    cat = client.post(
        "/api/categories",
        json={"name": "Física", "description": "Mecánica y termodinámica"},
    ).json()

    client.post(
        "/api/posts",
        json={
            "title": "Primera Ley de Newton",
            "excerpt": "Principio de inercia explicado.",
            "content_md": "Un cuerpo permanece en reposo.",
            "status": "published",
            "category_id": cat["id"],
        },
    )
    client.post(
        "/api/posts",
        json={
            "title": "Borrador Oculto",
            "excerpt": "No visible",
            "content_md": "Texto borrador",
            "status": "draft",
            "category_id": cat["id"],
        },
    )

    home = client.get("/")
    assert home.status_code == 200
    assert '<html lang="es">' in home.text
    assert home.text.count("<h1") == 1
    assert '<link rel="canonical" href="http://localhost:8000/">' in home.text
    assert "Primera Ley de Newton" in home.text
    assert "Borrador Oculto" not in home.text

    blog = client.get("/blog")
    assert blog.status_code == 200
    assert blog.text.count("<h1") == 1
    assert "Primera Ley de Newton" in blog.text
    assert "Borrador Oculto" not in blog.text


def test_post_detail_seo_katex_pygments_toc_and_related_posts(
    client: TestClient,
) -> None:
    cat = client.post("/api/categories", json={"name": "Física"}).json()

    related = client.post(
        "/api/posts",
        json={
            "title": "Segunda Ley de Newton",
            "excerpt": "Fuerza y aceleración.",
            "content_md": "Artículo sin fórmulas.",
            "status": "published",
            "category_id": cat["id"],
        },
    ).json()

    main_post = client.post(
        "/api/posts",
        json={
            "title": "Conservación de la Energía",
            "excerpt": "Cómo analizar energía cinética y potencial.",
            "content_md": (
                "## Introducción\n\n"
                "La energía cinética es $E_k = \\frac{1}{2} m v^2$.\n\n"
                "## Demostración\n\n"
                "$$E_m = E_k + E_p$$\n\n"
                "### Código en Python\n\n"
                "```python\n"
                "def kinetic(m, v):\n"
                "    return 0.5 * m * v**2\n"
                "```\n"
            ),
            "cover_image_url": "https://cdn.example.com/energia.webp",
            "cover_image_alt": "Esquema de péndulo simple",
            "sources": [
                {
                    "title": "Tipler & Mosca — Física para la ciencia y la tecnología",
                    "note": "Cap. 7: Conservación de la energía",
                },
                {
                    "title": "MIT OpenCourseWare 8.01",
                    "url": "https://ocw.mit.edu/courses/8-01sc-classical-mechanics-fall-2016/",
                },
            ],
            "status": "published",
            "category_id": cat["id"],
        },
    ).json()

    resp = client.get(f"/blog/{main_post['slug']}")
    assert resp.status_code == 200
    html = resp.text

    # SEO obligatorio
    assert html.count("<h1") == 1
    assert (
        f'<link rel="canonical" href="http://localhost:8000/blog/{main_post["slug"]}">'
        in html
    )
    assert '<meta property="og:type" content="article">' in html
    assert '<meta property="og:image" content="https://cdn.example.com/energia.webp">' in html
    assert 'alt="Esquema de péndulo simple"' in html

    # JSON-LD Article + BreadcrumbList
    ld_blocks = _extract_json_ld_blocks(html)
    ld_types = {block["@type"] for block in ld_blocks}
    assert ld_types == {"Article", "BreadcrumbList"}

    # Pygments, KaTeX condicional, tabla de contenidos, fuentes y relacionados
    assert 'class="codehilite"' in html
    assert "katex.min.js" in html
    assert 'aria-label="Tabla de contenido"' in html
    assert "Fuentes y referencias" in html
    assert "Tipler &amp; Mosca" in html
    assert "https://ocw.mit.edu/courses/8-01sc-classical-mechanics-fall-2016/" in html
    assert related["title"] in html

    # Un artículo SIN fórmulas NO debe cargar KaTeX (Core Web Vitals)
    no_math_resp = client.get(f"/blog/{related['slug']}")
    assert no_math_resp.status_code == 200
    assert "katex.min.js" not in no_math_resp.text


def test_draft_post_returns_404_and_slug_change_returns_301(
    client: TestClient,
) -> None:
    post = client.post(
        "/api/posts",
        json={
            "title": "Termodinámica Básica",
            "content_md": "Borrador inicial",
            "status": "draft",
        },
    ).json()

    # Un borrador nunca es visible públicamente
    draft_resp = client.get(f"/blog/{post['slug']}")
    assert draft_resp.status_code == 404
    assert "Página no encontrada" in draft_resp.text

    # Publicamos y luego cambiamos el slug
    client.post(f"/api/posts/{post['id']}/publish")
    updated = client.put(
        f"/api/posts/{post['id']}",
        json={"slug": "termodinamica-introduccion"},
    ).json()
    assert updated["slug"] == "termodinamica-introduccion"

    # El slug anterior debe responder con 301 permanente hacia el nuevo
    redirect_resp = client.get(
        "/blog/termodinamica-basica",
        follow_redirects=False,
    )
    assert redirect_resp.status_code == 301
    assert redirect_resp.headers["location"] == "/blog/termodinamica-introduccion"

    # El nuevo slug responde 200
    new_resp = client.get("/blog/termodinamica-introduccion")
    assert new_resp.status_code == 200
    assert "Termodinámica Básica" in new_resp.text


def test_category_page_404_and_static_cache_headers(client: TestClient) -> None:
    cat = client.post("/api/categories", json={"name": "Datos"}).json()
    client.post(
        "/api/posts",
        json={
            "title": "Regresión Lineal",
            "content_md": "Contenido",
            "status": "published",
            "category_id": cat["id"],
        },
    )

    cat_resp = client.get("/categoria/datos")
    assert cat_resp.status_code == 200
    assert cat_resp.text.count("<h1") == 1
    assert "Regresión Lineal" in cat_resp.text

    missing_cat = client.get("/categoria/inexistente")
    assert missing_cat.status_code == 404
    assert "Página no encontrada" in missing_cat.text

    # Ruta pública inexistente -> 404 HTML; ruta API inexistente -> 404 JSON
    missing_page = client.get("/ruta-desconocida")
    assert missing_page.status_code == 404
    assert "text/html" in missing_page.headers["content-type"]

    missing_api = client.get("/api/ruta-desconocida")
    assert missing_api.status_code == 404
    assert "application/json" in missing_api.headers["content-type"]

    # CSS estático servido con Cache-Control
    css_resp = client.get("/static/css/main.css")
    assert css_resp.status_code == 200
    assert "max-age=" in css_resp.headers.get("cache-control", "")


def test_giscus_comments_disabled_by_default_and_lazy_when_configured(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    post = client.post(
        "/api/posts",
        json={
            "title": "Prueba de Comentarios Giscus",
            "content_md": "Contenido de prueba.",
            "status": "published",
        },
    ).json()

    # Sin variables de entorno, Giscus no se incrusta (cero carga extra)
    for var in (
        "GISCUS_REPO",
        "GISCUS_REPO_ID",
        "GISCUS_CATEGORY",
        "GISCUS_CATEGORY_ID",
    ):
        monkeypatch.setenv(var, "")
    get_settings.cache_clear()
    try:
        resp_disabled = client.get(f"/blog/{post['slug']}")
        assert resp_disabled.status_code == 200
        assert "giscus-thread" not in resp_disabled.text
        assert "giscus.app/client.js" not in resp_disabled.text

        # Con variables configuradas, se incrusta al final del contenido con carga diferida
        monkeypatch.setenv("GISCUS_REPO", "juanma/blog-estudios")
        monkeypatch.setenv("GISCUS_REPO_ID", "R_kgDO12345")
        monkeypatch.setenv("GISCUS_CATEGORY", "Comentarios")
        monkeypatch.setenv("GISCUS_CATEGORY_ID", "DIC_kwDO12345")
        get_settings.cache_clear()

        resp_enabled = client.get(f"/blog/{post['slug']}")
        assert resp_enabled.status_code == 200
        html = resp_enabled.text
        assert 'id="giscus-thread"' in html
        assert 'data-repo="juanma/blog-estudios"' in html
        assert 'data-repo-id="R_kgDO12345"' in html
        assert 'data-category="Comentarios"' in html
        assert 'data-category-id="DIC_kwDO12345"' in html
        assert 'data-loading="lazy"' in html
        assert "IntersectionObserver" in html
        assert "https://giscus.app/client.js" in html
    finally:
        get_settings.cache_clear()
