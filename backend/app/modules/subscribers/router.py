from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.service import require_admin_role
from app.modules.subscribers import service
from app.modules.subscribers.schemas import SubscriberListResponse, SubscriberRead

api_router = APIRouter(
    prefix="/api/subscribers",
    tags=["subscribers"],
    dependencies=[Depends(require_admin_role)],
)

public_router = APIRouter(include_in_schema=False)


def _sanitize_next_path(next_url: str) -> str:
    """Evita open redirects permitiendo únicamente rutas relativas internas."""
    cleaned = next_url.strip()
    if not cleaned.startswith("/") or cleaned.startswith("//"):
        return "/"
    return cleaned.split("#", 1)[0].split("?", 1)[0] or "/"


@api_router.get("", response_model=SubscriberListResponse)
def list_subscribers(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> SubscriberListResponse:
    items, total = service.list_subscribers(db, skip=skip, limit=limit)
    return SubscriberListResponse(
        items=[SubscriberRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@public_router.post("/suscribirse")
def subscribe_from_form(
    email: str = Form(default=""),
    next_url: str = Form(default="/"),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    target = _sanitize_next_path(next_url)
    try:
        _, created = service.register_subscriber(db, email)
        sub_state = "ok" if created else "exists"
    except ValueError:
        sub_state = "invalid"

    query = urlencode({"sub": sub_state})
    return RedirectResponse(
        url=f"{target}?{query}#suscripcion",
        status_code=status.HTTP_303_SEE_OTHER,
    )
