from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.modules.auth.service import require_admin_role
from app.modules.donations import service
from app.modules.donations.schemas import (
    DonationSettingsRead,
    DonationSettingsUpdate,
)
from app.modules.seo import service as seo_service
from app.web.routes import (
    SeoMeta,
    base_context,
    render_not_found_page,
    templates,
    truncate_meta,
)

api_router = APIRouter(
    prefix="/api/donations",
    tags=["donations"],
    dependencies=[Depends(require_admin_role)],
)

public_router = APIRouter(include_in_schema=False)


@api_router.get("/settings", response_model=DonationSettingsRead)
def read_donation_settings(
    db: Session = Depends(get_db),
) -> DonationSettingsRead:
    return service.get_donation_settings(db)


@api_router.put("/settings", response_model=DonationSettingsRead)
def update_donation_settings(
    payload: DonationSettingsUpdate,
    db: Session = Depends(get_db),
) -> DonationSettingsRead:
    return service.update_donation_settings(db, payload)


@public_router.get("/donar", response_class=HTMLResponse)
def donate_page(
    request: Request,
    db: Session = Depends(get_db),
) -> HTMLResponse:
    donation_config = service.get_donation_settings(db)
    if not donation_config.enabled:
        return render_not_found_page(request, donations_enabled=False)

    settings = get_settings()
    site_url = settings.site_url.rstrip("/")

    seo = SeoMeta(
        title=truncate_meta(f"Apoyar el proyecto | {settings.app_name}", 60),
        description=truncate_meta(
            donation_config.description
            or "Cómo apoyar el Blog de Estudios para sostener el dominio, el servidor y nuevos apuntes abiertos.",
            155,
        ),
        canonical_url=f"{site_url}/donar",
    )
    breadcrumb_json_ld = seo_service.build_breadcrumb_json_ld(
        [("Inicio", "/"), ("Donar", "/donar")],
        site_url=site_url,
    )

    context = {
        **base_context(seo=seo, active_nav="donate", donations_enabled=True),
        "donation_config": donation_config,
        "donation_links": service.build_donation_links(donation_config),
        "breadcrumb_json_ld": breadcrumb_json_ld,
    }
    return templates.TemplateResponse(
        request=request,
        name="donate.html",
        context=context,
    )
