from __future__ import annotations

from datetime import datetime, timezone
from email.utils import format_datetime
import json
import xml.etree.ElementTree as ET

from sqlalchemy.orm import Session

from app.modules.categories import service as categories_service
from app.modules.donations import service as donations_service
from app.modules.posts import service as posts_service
from app.modules.posts.models import Post

_SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
_ATOM_NS = "http://www.w3.org/2005/Atom"


def _normalize_site_url(site_url: str) -> str:
    return site_url.rstrip("/")


def _format_iso_utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def _format_rfc2822_utc(dt: datetime | None) -> str:
    target = dt or datetime.now(timezone.utc)
    if target.tzinfo is None:
        target = target.replace(tzinfo=timezone.utc)
    return format_datetime(target.astimezone(timezone.utc), usegmt=True)


def generate_sitemap_xml(db: Session, *, site_url: str) -> str:
    """Genera un sitemap.xml dinámico solo con páginas públicas y artículos publicados."""
    base = _normalize_site_url(site_url)
    published_posts = posts_service.list_all_published_posts_for_seo(db)
    categories_with_counts = categories_service.list_categories_with_published_counts(db)

    urlset = ET.Element("urlset", {"xmlns": _SITEMAP_NS})

    def _add_url(
        loc: str,
        *,
        lastmod: str | None = None,
        changefreq: str | None = None,
        priority: str | None = None,
    ) -> None:
        url_el = ET.SubElement(urlset, "url")
        ET.SubElement(url_el, "loc").text = loc
        if lastmod:
            ET.SubElement(url_el, "lastmod").text = lastmod
        if changefreq:
            ET.SubElement(url_el, "changefreq").text = changefreq
        if priority:
            ET.SubElement(url_el, "priority").text = priority

    latest_mod = (
        _format_iso_utc(published_posts[0].updated_at or published_posts[0].published_at)
        if published_posts
        else None
    )
    _add_url(f"{base}/", lastmod=latest_mod, changefreq="daily", priority="1.0")
    _add_url(f"{base}/blog", lastmod=latest_mod, changefreq="daily", priority="0.9")
    if donations_service.is_donations_enabled(db):
        _add_url(f"{base}/donar", changefreq="monthly", priority="0.5")

    # Solo incluimos categorías que tienen al menos un artículo publicado
    for category, count in categories_with_counts:
        if count > 0:
            _add_url(
                f"{base}/categoria/{category.slug}",
                lastmod=_format_iso_utc(category.updated_at),
                changefreq="weekly",
                priority="0.7",
            )

    for post in published_posts:
        _add_url(
            f"{base}/blog/{post.slug}",
            lastmod=_format_iso_utc(post.updated_at or post.published_at),
            changefreq="monthly",
            priority="0.8",
        )

    xml_bytes = ET.tostring(urlset, encoding="utf-8", xml_declaration=True)
    return xml_bytes.decode("utf-8")


def generate_robots_txt(*, site_url: str) -> str:
    """Genera robots.txt permitiendo rastrear el blog y bloqueando /api y /admin."""
    base = _normalize_site_url(site_url)
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /api/",
        "Disallow: /api",
        "Disallow: /admin/",
        "Disallow: /admin",
        "",
        f"Sitemap: {base}/sitemap.xml",
    ]
    return "\n".join(lines) + "\n"


def generate_rss_xml(
    db: Session,
    *,
    site_url: str,
    blog_title: str,
    blog_description: str,
    limit: int = 20,
) -> str:
    """Genera el feed RSS 2.0 con los últimos artículos publicados."""
    base = _normalize_site_url(site_url)
    posts = posts_service.list_all_published_posts_for_seo(db, limit=limit)

    ET.register_namespace("atom", _ATOM_NS)
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = blog_title
    ET.SubElement(channel, "link").text = f"{base}/"
    ET.SubElement(channel, "description").text = blog_description
    ET.SubElement(channel, "language").text = "es"

    atom_link = ET.SubElement(
        channel,
        f"{{{_ATOM_NS}}}link",
        {
            "href": f"{base}/rss.xml",
            "rel": "self",
            "type": "application/rss+xml",
        },
    )
    _ = atom_link

    if posts:
        latest_dt = posts[0].published_at or posts[0].updated_at
        ET.SubElement(channel, "lastBuildDate").text = _format_rfc2822_utc(latest_dt)

    for post in posts:
        item = ET.SubElement(channel, "item")
        post_url = f"{base}/blog/{post.slug}"
        ET.SubElement(item, "title").text = post.title
        ET.SubElement(item, "link").text = post_url
        guid = ET.SubElement(item, "guid", {"isPermaLink": "true"})
        guid.text = post_url
        ET.SubElement(item, "pubDate").text = _format_rfc2822_utc(
            post.published_at or post.created_at
        )
        ET.SubElement(item, "description").text = post.effective_meta_description
        if post.category is not None:
            ET.SubElement(item, "category").text = post.category.name

    xml_bytes = ET.tostring(rss, encoding="utf-8", xml_declaration=True)
    return xml_bytes.decode("utf-8")


def build_article_json_ld(
    post: Post,
    *,
    site_url: str,
    author_name: str | None = None,
    publisher_name: str = "Blog de Estudios",
) -> str:
    """Construye el JSON-LD schema.org tipo Article para motores de búsqueda."""
    base = _normalize_site_url(site_url)
    article_url = f"{base}/blog/{post.slug}"
    resolved_author = author_name or post.author_display_name
    payload: dict[str, object] = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": post.effective_meta_title,
        "description": post.effective_meta_description,
        "mainEntityOfPage": {
            "@type": "WebPage",
            "@id": article_url,
        },
        "url": article_url,
        "inLanguage": "es",
        "author": {
            "@type": "Person",
            "name": resolved_author,
        },
        "publisher": {
            "@type": "Organization",
            "name": publisher_name,
        },
        "datePublished": _format_iso_utc(post.published_at or post.created_at),
        "dateModified": _format_iso_utc(post.updated_at or post.published_at),
    }
    if post.cover_image_url:
        payload["image"] = [post.cover_image_url]
    if post.category is not None:
        payload["articleSection"] = post.category.name
    if post.sources:
        payload["citation"] = [
            source.get("url") or source.get("title")
            for source in post.sources
            if source.get("url") or source.get("title")
        ]

    # Evita que secuencias `</` dentro de un texto rompan la etiqueta <script>
    return json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")


def build_breadcrumb_json_ld(
    crumbs: list[tuple[str, str]],
    *,
    site_url: str,
) -> str:
    """Construye el JSON-LD schema.org tipo BreadcrumbList."""
    base = _normalize_site_url(site_url)
    item_list = []
    for position, (name, path) in enumerate(crumbs, start=1):
        full_url = path if path.startswith("http") else f"{base}{path}"
        item_list.append(
            {
                "@type": "ListItem",
                "position": position,
                "name": name,
                "item": full_url,
            }
        )
    payload = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": item_list,
    }
    return json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
