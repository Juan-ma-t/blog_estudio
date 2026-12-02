from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import Lock
import time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import HTTPException, status
import jwt
from jwt import InvalidTokenError

from app.core.config import get_settings

# Argon2id con parámetros modernos recomendados por OWASP
_password_hasher = PasswordHasher()
# Hash ficticio para mantener tiempo de verificación constante si el email no existe
_DUMMY_PASSWORD_HASH = _password_hasher.hash("dummy-password-for-timing-protection")


def hash_password(password: str) -> str:
    """Genera un hash Argon2id seguro para almacenar en la base de datos."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verifica una contraseña en texto plano contra un hash Argon2id."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


def verify_dummy_password(plain_password: str) -> None:
    """Ejecuta una verificación ficticia para mitigar enumeración de usuarios por tiempo."""
    verify_password(plain_password, _DUMMY_PASSWORD_HASH)


def password_needs_rehash(password_hash: str) -> bool:
    return _password_hasher.check_needs_rehash(password_hash)


def create_access_token(
    subject: str,
    *,
    expires_minutes: int | None = None,
) -> tuple[str, int]:
    """Emite un JWT firmado con HS256 y devuelve (token, segundos_hasta_expiración)."""
    settings = get_settings()
    ttl_minutes = (
        expires_minutes if expires_minutes is not None else settings.jwt_expire_minutes
    )
    now = datetime.now(timezone.utc)
    expire_at = now + timedelta(minutes=ttl_minutes)
    payload = {
        "sub": subject,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire_at.timestamp()),
    }
    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return token, ttl_minutes * 60


def decode_access_token(token: str) -> dict[str, object]:
    """Valida firma, vigencia y tipo del JWT; lanza 401 si es inválido o expiró."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticación inválido o expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    if payload.get("type") != "access" or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticación inválido.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


class LoginRateLimiter:
    """Limitador de intentos fallidos de login por IP usando ventana deslizante en memoria."""

    def __init__(self) -> None:
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, key: str, now: float, window_seconds: int) -> deque[float]:
        cutoff = now - window_seconds
        bucket = self._attempts[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        return bucket

    def check_allowed(self, key: str) -> None:
        settings = get_settings()
        max_attempts = settings.login_rate_limit_attempts
        window_seconds = settings.login_rate_limit_window_seconds
        now = time.monotonic()

        with self._lock:
            bucket = self._prune(key, now, window_seconds)
            if len(bucket) >= max_attempts:
                retry_after = max(1, int(window_seconds - (now - bucket[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=(
                        "Demasiados intentos fallidos de inicio de sesión. "
                        f"Intenta de nuevo en {retry_after} segundos."
                    ),
                    headers={"Retry-After": str(retry_after)},
                )

    def record_failure(self, key: str) -> None:
        settings = get_settings()
        now = time.monotonic()
        with self._lock:
            bucket = self._prune(key, now, settings.login_rate_limit_window_seconds)
            bucket.append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def clear_all(self) -> None:
        with self._lock:
            self._attempts.clear()


login_rate_limiter = LoginRateLimiter()
