from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.core.config import get_settings
from app.modules.donations import service
from app.modules.seo import service as seo_service
from app.web.routes import SeoMeta, base_context, templates, truncate_meta

router = APIRouter(include_in_schema=False)


@router.get("/donar", response_class=HTMLResponse)
def donate_page(request: Request) -> HTMLResponse:
    settings = get_settings()
    site_url = settings.site_url.rstrip("/")

    seo = SeoMeta(
        title=truncate_meta(f"Apoyar el proyecto | {settings.app_name}", 60),
        description=truncate_meta(
            "Cómo apoyar el Blog de Estudios para sostener el dominio, el servidor y nuevos apuntes abiertos.",
            155,
        ),
        canonical_url=f"{site_url}/donar",
    )
    breadcrumb_json_ld = seo_service.build_breadcrumb_json_ld(
        [("Inicio", "/"), ("Donar", "/donar")],
        site_url=site_url,
    )

    context = {
        **base_context(seo=seo, active_nav="donate"),
        "donation_links": service.get_donation_links(),
        "breadcrumb_json_ld": breadcrumb_json_ld,
    }
    return templates.TemplateResponse(
        request=request,
        name="donate.html",
        context=context,
    )
