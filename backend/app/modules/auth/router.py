from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth import service
from app.modules.auth.models import AdminUser
from app.modules.auth.schemas import AdminUserRead, LoginRequest, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _extract_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first_ip = forwarded.split(",")[0].strip()
        if first_ip:
            return first_ip
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    admin, token, expires_in = service.authenticate_admin(
        db,
        email=payload.email,
        password=payload.password,
        client_ip=_extract_client_ip(request),
    )
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=AdminUserRead.model_validate(admin),
    )


@router.get("/me", response_model=AdminUserRead)
def read_current_admin(
    current_admin: AdminUser = Depends(service.get_current_admin),
) -> AdminUserRead:
    return AdminUserRead.model_validate(current_admin)
