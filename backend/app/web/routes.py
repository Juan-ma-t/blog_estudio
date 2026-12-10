from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import math
from pathlib import Path

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.modules.analytics import service as analytics_service
from app.modules.categories import service as categories_service
from app.modules.donations import service as donations_service
from app.modules.posts import service as posts_service
from app.modules.seo import service as seo_service
from app.web.markdown import render_markdown

WEB_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = WEB_DIR / "templates"
STATIC_DIR = WEB_DIR / "static"

_MESES_ES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)

_POSTS_PER_PAGE = 10
_DEFAULT_SITE_DESCRIPTION = (
    "Apuntes y artículos de estudio sobre física, programación, análisis de datos e ingeniería."
)


def _format_date_es(value: datetime | None) -> str:
    """Formatea una fecha en español sin depender del locale del sistema operativo."""
    if value is None:
        return ""
    return f"{value.day} de {_MESES_ES[value.month - 1]} de {value.year}"


def truncate_meta(text: str, max_length: int) -> str:
    """Recorta textos SEO respetando palabras completas dentro del límite recomendado."""
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_length:
        return cleaned
    clipped = cleaned[: max_length - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return f"{clipped}…"


_truncate_meta = truncate_meta


@dataclass(frozen=True)
class SeoMeta:
    """Metadatos SEO que el template base inyecta en <head>."""

    title: str
    description: str
    canonical_url: str
    og_type: str = "website"
    og_image: str | None = None
    published_time: str | None = None
    modified_time: str | None = None


templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
templates.env.filters["format_date_es"] = _format_date_es

router = APIRouter(include_in_schema=False)


def base_context(
    *,
    seo: SeoMeta,
    active_nav: str = "",
    donations_enabled: bool = False,
) -> dict[str, object]:
    settings = get_settings()
    return {
        "site_name": settings.app_name,
        "site_url": settings.site_url.rstrip("/"),
        "admin_panel_url": settings.admin_panel_url.strip().rstrip("/"),
        "cloudflare_web_analytics_token": settings.cloudflare_web_analytics_token.strip(),
        "current_year": datetime.now(timezone.utc).year,
        "active_nav": active_nav,
        "donations_enabled": donations_enabled,
        "seo": seo,
    }


_base_context = base_context


def render_not_found_page(
    request: Request,
    *,
    donations_enabled: bool = False,
) -> HTMLResponse:
    """Renderiza una página 404 semántica con código HTTP 404 real."""
    settings = get_settings()
    site_url = settings.site_url.rstrip("/")
    seo = SeoMeta(
        title=_truncate_meta(f"Página no encontrada | {settings.app_name}", 60),
        description="La página solicitada no existe o todavía no está publicada.",
        canonical_url=f"{site_url}{request.url.path}",
    )
    return templates.TemplateResponse(
        request=request,
        name="404.html",
        context=_base_context(seo=seo, donations_enabled=donations_enabled),
        status_code=status.HTTP_404_NOT_FOUND,
    )


@router.get("/favicon.ico", include_in_schema=False)
def favicon_ico() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "favicon.ico",
        media_type="image/x-icon",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.get("/", response_class=HTMLResponse)
def home_page(
    request: Request,
    db: Session = Depends(get_db),
) -> HTMLResponse:
    settings = get_settings()
    site_url = settings.site_url.rstrip("/")

    latest_posts, _ = posts_service.list_published_posts(db, skip=0, limit=5)
    categories = categories_service.list_categories_with_published_counts(db)
    donations_enabled = donations_service.is_donations_enabled(db)

    seo = SeoMeta(
        title=_truncate_meta(f"{settings.app_name} | Apuntes técnicos", 60),
        description=_truncate_meta(_DEFAULT_SITE_DESCRIPTION, 155),
        canonical_url=f"{site_url}/",
    )
    context = {
        **_base_context(
            seo=seo,
            active_nav="home",
            donations_enabled=donations_enabled,
        ),
        "posts": latest_posts,
        "categories": categories,
        "sub_status": request.query_params.get("sub"),
        "subscribe_next_url": "/",
    }
    analytics_service.record_page_view(db, request=request, path="/")
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context=context,
    )


@router.get("/blog", response_class=HTMLResponse)
def blog_list_page(
    request: Request,
    page: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    settings = get_settings()
    site_url = settings.site_url.rstrip("/")
    donations_enabled = donations_service.is_donations_enabled(db)

    skip = (page - 1) * _POSTS_PER_PAGE
    posts, total = posts_service.list_published_posts(
        db,
        skip=skip,
        limit=_POSTS_PER_PAGE,
    )
    total_pages = max(1, math.ceil(total / _POSTS_PER_PAGE))
    if page > total_pages and total > 0:
        return render_not_found_page(request, donations_enabled=donations_enabled)

    categories = categories_service.list_categories_with_published_counts(db)

    canonical_path = "/blog" if page == 1 else f"/blog?page={page}"
    title_suffix = "" if page == 1 else f" (Página {page})"
    seo = SeoMeta(
        title=_truncate_meta(f"Artículos{title_suffix} | {settings.app_name}", 60),
        description=_truncate_meta(
            "Listado de artículos publicados sobre física, programación, datos e ingeniería.",
            155,
        ),
        canonical_url=f"{site_url}{canonical_path}",
    )
    breadcrumb_json_ld = seo_service.build_breadcrumb_json_ld(
        [("Inicio", "/"), ("Artículos", "/blog")],
        site_url=site_url,
    )

    prev_url = (
        f"{site_url}/blog"
        if page == 2
        else (f"{site_url}/blog?page={page - 1}" if page > 2 else None)
    )
    next_url = f"{site_url}/blog?page={page + 1}" if page < total_pages else None

    context = {
        **_base_context(
            seo=seo,
            active_nav="blog",
            donations_enabled=donations_enabled,
        ),
        "posts": posts,
        "total": total,
        "page": page,
        "total_pages": total_pages,
        "categories": categories,
        "breadcrumb_json_ld": breadcrumb_json_ld,
        "prev_url": prev_url,
        "next_url": next_url,
    }
    analytics_service.record_page_view(db, request=request, path=canonical_path)
    return templates.TemplateResponse(
        request=request,
        name="blog_list.html",
        context=context,
    )


@router.get("/blog/{slug}", response_class=HTMLResponse)
def post_detail_page(
    slug: str,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    settings = get_settings()
    site_url = settings.site_url.rstrip("/")
    donations_enabled = donations_service.is_donations_enabled(db)

    post = posts_service.get_published_post_by_slug(db, slug)
    if post is None:
        # Si el slug cambió anteriormente, respondemos con 301 al slug actual
        redirect_slug = posts_service.find_published_redirect_slug(db, slug)
        if redirect_slug is not None:
            return RedirectResponse(
                url=f"/blog/{redirect_slug}",
                status_code=status.HTTP_301_MOVED_PERMANENTLY,
            )
        return render_not_found_page(request, donations_enabled=donations_enabled)

    rendered = render_markdown(post.content_md)
    related_posts = posts_service.list_related_posts(db, post, limit=3)

    meta_title = _truncate_meta(
        f"{post.effective_meta_title} | {settings.app_name}"
        if not post.meta_title
        else post.effective_meta_title,
        60,
    )
    meta_description = _truncate_meta(
        post.effective_meta_description or _DEFAULT_SITE_DESCRIPTION,
        155,
    )

    published_iso = (
        post.published_at.astimezone(timezone.utc).isoformat(timespec="seconds")
        if post.published_at
        else None
    )
    modified_iso = (
        post.updated_at.astimezone(timezone.utc).isoformat(timespec="seconds")
        if post.updated_at
        else None
    )

    seo = SeoMeta(
        title=meta_title,
        description=meta_description,
        canonical_url=f"{site_url}/blog/{post.slug}",
        og_type="article",
        og_image=post.cover_image_url,
        published_time=published_iso,
        modified_time=modified_iso,
    )

    crumbs: list[tuple[str, str]] = [("Inicio", "/"), ("Artículos", "/blog")]
    if post.category is not None:
        crumbs.append((post.category.name, f"/categoria/{post.category.slug}"))
    crumbs.append((post.title, f"/blog/{post.slug}"))

    article_json_ld = seo_service.build_article_json_ld(
        post,
        site_url=site_url,
        publisher_name=settings.app_name,
    )
    breadcrumb_json_ld = seo_service.build_breadcrumb_json_ld(
        crumbs,
        site_url=site_url,
    )

    giscus_config: dict[str, str] | None = None
    if settings.giscus_enabled:
        giscus_config = {
            "repo": settings.giscus_repo.strip(),
            "repo_id": settings.giscus_repo_id.strip(),
            "category": settings.giscus_category.strip(),
            "category_id": settings.giscus_category_id.strip(),
            "mapping": settings.giscus_mapping.strip() or "pathname",
            "theme": settings.giscus_theme.strip() or "light",
            "lang": settings.giscus_lang.strip() or "es",
        }

    context = {
        **_base_context(
            seo=seo,
            active_nav="blog",
            donations_enabled=donations_enabled,
        ),
        "post": post,
        "rendered": rendered,
        "related_posts": related_posts,
        "article_json_ld": article_json_ld,
        "breadcrumb_json_ld": breadcrumb_json_ld,
        "giscus": giscus_config,
        "sub_status": request.query_params.get("sub"),
        "subscribe_next_url": f"/blog/{post.slug}",
    }
    analytics_service.record_page_view(
        db,
        request=request,
        path=f"/blog/{post.slug}",
        post_id=post.id,
    )
    return templates.TemplateResponse(
        request=request,
        name="post_detail.html",
        context=context,
    )


@router.get("/categoria/{slug}", response_class=HTMLResponse)
def category_detail_page(
    slug: str,
    request: Request,
    page: int = Query(default=1, ge=1),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    settings = get_settings()
    site_url = settings.site_url.rstrip("/")
    donations_enabled = donations_service.is_donations_enabled(db)

    category = categories_service.find_category_by_slug(db, slug)
    if category is None:
        return render_not_found_page(request, donations_enabled=donations_enabled)

    skip = (page - 1) * _POSTS_PER_PAGE
    posts, total = posts_service.list_published_posts(
        db,
        skip=skip,
        limit=_POSTS_PER_PAGE,
        category_slug=category.slug,
    )
    total_pages = max(1, math.ceil(total / _POSTS_PER_PAGE))
    if page > total_pages and total > 0:
        return render_not_found_page(request, donations_enabled=donations_enabled)

    canonical_path = (
        f"/categoria/{category.slug}"
        if page == 1
        else f"/categoria/{category.slug}?page={page}"
    )
    description = (
        category.description
        or f"Artículos de estudio publicados en la categoría {category.name}."
    )
    seo = SeoMeta(
        title=_truncate_meta(f"{category.name} | {settings.app_name}", 60),
        description=_truncate_meta(description, 155),
        canonical_url=f"{site_url}{canonical_path}",
    )
    breadcrumb_json_ld = seo_service.build_breadcrumb_json_ld(
        [
            ("Inicio", "/"),
            ("Artículos", "/blog"),
            (category.name, f"/categoria/{category.slug}"),
        ],
        site_url=site_url,
    )

    prev_url = (
        f"{site_url}/categoria/{category.slug}"
        if page == 2
        else (
            f"{site_url}/categoria/{category.slug}?page={page - 1}"
            if page > 2
            else None
        )
    )
    next_url = (
        f"{site_url}/categoria/{category.slug}?page={page + 1}"
        if page < total_pages
        else None
    )

    context = {
        **_base_context(
            seo=seo,
            active_nav="blog",
            donations_enabled=donations_enabled,
        ),
        "category": category,
        "posts": posts,
        "total": total,
        "page": page,
        "total_pages": total_pages,
        "breadcrumb_json_ld": breadcrumb_json_ld,
        "prev_url": prev_url,
        "next_url": next_url,
    }
    analytics_service.record_page_view(db, request=request, path=canonical_path)
    return templates.TemplateResponse(
        request=request,
        name="category_detail.html",
        context=context,
    )
