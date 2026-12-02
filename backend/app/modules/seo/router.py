from fastapi import APIRouter, Depends, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.modules.seo import service

router = APIRouter(tags=["seo"])

_DEFAULT_BLOG_DESCRIPTION = (
    "Apuntes y artículos técnicos de física, programación, análisis de datos e ingeniería."
)


@router.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml(db: Session = Depends(get_db)) -> Response:
    settings = get_settings()
    xml_content = service.generate_sitemap_xml(db, site_url=settings.site_url)
    return Response(
        content=xml_content,
        media_type="application/xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=300"},
    )


@router.get("/robots.txt", include_in_schema=False)
def robots_txt() -> PlainTextResponse:
    settings = get_settings()
    txt_content = service.generate_robots_txt(site_url=settings.site_url)
    return PlainTextResponse(
        content=txt_content,
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/rss.xml", include_in_schema=False)
def rss_xml(db: Session = Depends(get_db)) -> Response:
    settings = get_settings()
    xml_content = service.generate_rss_xml(
        db,
        site_url=settings.site_url,
        blog_title=settings.app_name,
        blog_description=_DEFAULT_BLOG_DESCRIPTION,
    )
    return Response(
        content=xml_content,
        media_type="application/rss+xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=300"},
    )
