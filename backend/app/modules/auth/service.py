from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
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
from app.modules.auth.models import AdminUser

# HTTPBearer agrega automáticamente el botón "Authorize" en Swagger (/docs)
_bearer_scheme = HTTPBearer(auto_error=False)


def get_admin_by_email(db: Session, email: str) -> AdminUser | None:
    normalized = email.strip().lower()
    return db.scalar(select(AdminUser).where(AdminUser.email == normalized))


def upsert_single_admin(db: Session, *, email: str, password: str) -> AdminUser:
    """Crea el único usuario administrador o actualiza sus credenciales si ya existe."""
    normalized_email = email.strip().lower()
    if len(password) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")

    existing = db.scalar(select(AdminUser).order_by(AdminUser.id.asc()).limit(1))
    hashed = hash_password(password)

    if existing is None:
        admin = AdminUser(email=normalized_email, password_hash=hashed)
        db.add(admin)
    else:
        admin = existing
        admin.email = normalized_email
        admin.password_hash = hashed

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
    """Autentica al autor aplicando rate limiting y devuelve (usuario, jwt, expires_in)."""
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
    """Dependencia FastAPI que exige un token JWT válido en Authorization: Bearer."""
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
    if admin is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario administrador no encontrado.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return admin
