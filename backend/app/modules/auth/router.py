from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth import service
from app.modules.auth.models import AdminUser
from app.modules.auth.schemas import (
    AdminUserRead,
    LoginRequest,
    TokenResponse,
    UserCreate,
    UserUpdate,
)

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


@router.get("/users", response_model=list[AdminUserRead])
def list_users(
    _admin: AdminUser = Depends(service.require_admin_role),
    db: Session = Depends(get_db),
) -> list[AdminUserRead]:
    return [AdminUserRead.model_validate(u) for u in service.list_users(db)]


@router.post(
    "/users",
    response_model=AdminUserRead,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    payload: UserCreate,
    _admin: AdminUser = Depends(service.require_admin_role),
    db: Session = Depends(get_db),
) -> AdminUserRead:
    created = service.create_user(db, payload)
    return AdminUserRead.model_validate(created)


@router.put("/users/{user_id}", response_model=AdminUserRead)
def update_user(
    user_id: int,
    payload: UserUpdate,
    admin: AdminUser = Depends(service.require_admin_role),
    db: Session = Depends(get_db),
) -> AdminUserRead:
    updated = service.update_user(
        db,
        user_id=user_id,
        payload=payload,
        actor=admin,
    )
    return AdminUserRead.model_validate(updated)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    admin: AdminUser = Depends(service.require_admin_role),
    db: Session = Depends(get_db),
) -> Response:
    service.delete_user(db, user_id=user_id, actor=admin)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
