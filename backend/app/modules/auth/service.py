from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    login_rate_limiter,
    password_needs_rehash,
    verify_dummy_password,
    verify_password,
)
from app.modules.auth.models import AdminUser, UserRole
from app.modules.auth.schemas import UserCreate, UserUpdate

# HTTPBearer agrega automáticamente el botón "Authorize" en Swagger (/docs)
_bearer_scheme = HTTPBearer(auto_error=False)


def get_admin_by_email(db: Session, email: str) -> AdminUser | None:
    normalized = email.strip().lower()
    return db.scalar(select(AdminUser).where(AdminUser.email == normalized))


def upsert_single_admin(
    db: Session,
    *,
    email: str,
    password: str,
    name: str = "Juanma",
) -> AdminUser:
    """Crea el usuario administrador principal o actualiza sus credenciales si ya existe."""
    normalized_email = email.strip().lower()
    if len(password) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")

    existing = db.scalar(
        select(AdminUser)
        .where(AdminUser.role == UserRole.ADMIN.value)
        .order_by(AdminUser.id.asc())
        .limit(1)
    )
    hashed = hash_password(password)

    if existing is None:
        admin = AdminUser(
            name=name.strip() or "Juanma",
            email=normalized_email,
            password_hash=hashed,
            role=UserRole.ADMIN.value,
            is_active=True,
        )
        db.add(admin)
    else:
        admin = existing
        admin.email = normalized_email
        admin.password_hash = hashed
        admin.is_active = True
        if name.strip():
            admin.name = name.strip()

    db.commit()
    db.refresh(admin)
    return admin


def authenticate_admin(
    db: Session,
    *,
    email: str,
    password: str,
    client_ip: str,
) -> tuple[AdminUser, str, int]:
    """Autentica a un usuario activo (admin o escritor) aplicando rate limiting."""
    login_rate_limiter.check_allowed(client_ip)

    admin = get_admin_by_email(db, email)
    if admin is None:
        verify_dummy_password(password)
        login_rate_limiter.record_failure(client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )

    if not verify_password(password, admin.password_hash):
        login_rate_limiter.record_failure(client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )

    if not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta cuenta está desactivada. Contacta al administrador.",
        )

    # Si Argon2 mejora sus parámetros en futuras versiones, re-hasheamos al vuelo
    if password_needs_rehash(admin.password_hash):
        admin.password_hash = hash_password(password)
        db.commit()
        db.refresh(admin)

    login_rate_limiter.reset(client_ip)
    token, expires_in = create_access_token(str(admin.id))
    return admin, token, expires_in


def get_current_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> AdminUser:
    """Dependencia FastAPI que exige un JWT válido de un usuario activo (admin o escritor)."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Se requiere autenticación con token Bearer.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    try:
        admin_id = int(str(payload["sub"]))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticación inválido.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    admin = db.get(AdminUser, admin_id)
    if admin is None or not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado o desactivado.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return admin


def require_admin_role(
    current_user: AdminUser = Depends(get_current_admin),
) -> AdminUser:
    """Dependencia FastAPI restringida únicamente a administradores (no escritores)."""
    if current_user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta acción requiere permisos de administrador.",
        )
    return current_user


# --- Gestión de usuarios (solo para rol admin) ---


def list_users(db: Session) -> list[AdminUser]:
    stmt = select(AdminUser).order_by(AdminUser.created_at.asc(), AdminUser.id.asc())
    return list(db.scalars(stmt).all())


def create_user(db: Session, payload: UserCreate) -> AdminUser:
    user = AdminUser(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=payload.role.value,
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario registrado con ese correo.",
        ) from None
    db.refresh(user)
    return user


def update_user(
    db: Session,
    *,
    user_id: int,
    payload: UserUpdate,
    actor: AdminUser,
) -> AdminUser:
    target = db.get(AdminUser, user_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario con id {user_id} no encontrado.",
        )

    updates = payload.model_dump(exclude_unset=True)

    # Evita que el administrador se bloquee a sí mismo fuera del panel
    if target.id == actor.id:
        if updates.get("is_active") is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes desactivar tu propia cuenta.",
            )
        if "role" in updates and updates["role"] != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No puedes quitarte el rol de administrador a ti mismo.",
            )

    if "name" in updates and updates["name"] is not None:
        target.name = updates["name"]
    if "role" in updates and updates["role"] is not None:
        target.role = UserRole(updates["role"]).value
    if "is_active" in updates and updates["is_active"] is not None:
        target.is_active = bool(updates["is_active"])
    if "password" in updates and updates["password"] is not None:
        target.password_hash = hash_password(updates["password"])

    db.commit()
    db.refresh(target)
    return target


def delete_user(db: Session, *, user_id: int, actor: AdminUser) -> None:
    if user_id == actor.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes eliminar tu propia cuenta.",
        )
    target = db.get(AdminUser, user_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario con id {user_id} no encontrado.",
        )
    db.delete(target)
    db.commit()
