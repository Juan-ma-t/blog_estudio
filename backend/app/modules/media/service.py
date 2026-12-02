from __future__ import annotations

from datetime import datetime, timezone
import io
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
import httpx
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import BACKEND_DIR, get_settings
from app.modules.media.models import Media

LOCAL_UPLOADS_DIR = BACKEND_DIR / "uploads"
_ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


def convert_image_to_webp(
    raw_bytes: bytes,
    *,
    max_size_bytes: int,
    quality: int = 85,
) -> tuple[bytes, int, int]:
    """Valida tamaño y formato real (JPG, PNG, WebP) y convierte la imagen a WebP."""
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo de imagen está vacío.",
        )

    if len(raw_bytes) > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"La imagen supera el tamaño máximo permitido ({max_mb} MB).",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            if img.format not in _ALLOWED_IMAGE_FORMATS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Formato no permitido. Solo se aceptan imágenes JPG, PNG o WebP.",
                )

            # Aplica orientación EXIF antes de leer dimensiones y exportar
            normalized = ImageOps.exif_transpose(img)
            if normalized.mode in ("RGBA", "LA") or (
                normalized.mode == "P" and "transparency" in normalized.info
            ):
                converted = normalized.convert("RGBA")
            else:
                converted = normalized.convert("RGB")

            width, height = converted.size
            output = io.BytesIO()
            converted.save(output, format="WEBP", quality=quality, method=6)
            return output.getvalue(), width, height
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo subido no es una imagen válida (JPG, PNG o WebP).",
        ) from None


def _build_storage_path() -> str:
    now = datetime.now(timezone.utc)
    return f"{now.year:04d}/{now.month:02d}/{uuid4().hex}.webp"


def _upload_to_supabase_storage(storage_path: str, webp_bytes: bytes) -> str:
    """Sube el WebP al bucket configurado en Supabase Storage y devuelve su URL pública."""
    settings = get_settings()
    base_url = settings.supabase_url.rstrip("/")
    bucket = settings.supabase_storage_bucket.strip()
    secret_key = settings.supabase_service_role_key.strip()

    upload_url = f"{base_url}/storage/v1/object/{bucket}/{storage_path}"
    headers = {
        "Authorization": f"Bearer {secret_key}",
        "apikey": secret_key,
        "Content-Type": "image/webp",
        "Cache-Control": "31536000",
        "x-upsert": "false",
    }

    try:
        response = httpx.post(
            upload_url,
            content=webp_bytes,
            headers=headers,
            timeout=20.0,
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="No se pudo conectar con Supabase Storage para subir la imagen.",
        ) from None

    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                "Supabase Storage rechazó la subida de la imagen "
                f"(HTTP {response.status_code}). Verifica bucket y permisos."
            ),
        )

    return f"{base_url}/storage/v1/object/public/{bucket}/{storage_path}"


def _delete_from_supabase_storage(storage_path: str) -> None:
    settings = get_settings()
    base_url = settings.supabase_url.rstrip("/")
    bucket = settings.supabase_storage_bucket.strip()
    secret_key = settings.supabase_service_role_key.strip()

    delete_url = f"{base_url}/storage/v1/object/{bucket}/{storage_path}"
    headers = {
        "Authorization": f"Bearer {secret_key}",
        "apikey": secret_key,
    }
    try:
        httpx.delete(delete_url, headers=headers, timeout=15.0)
    except httpx.HTTPError:
        # Si falla la limpieza remota, no bloqueamos el borrado del registro en BD
        pass


def _upload_to_local_disk(
    storage_path: str,
    webp_bytes: bytes,
    *,
    uploads_dir: Path | None = None,
) -> str:
    """Respaldo local en desarrollo cuando Supabase Storage aún no está configurado."""
    settings = get_settings()
    root = uploads_dir or LOCAL_UPLOADS_DIR
    destination = root / storage_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(webp_bytes)
    return f"{settings.site_url.rstrip('/')}/uploads/{storage_path}"


def _delete_from_local_disk(
    storage_path: str,
    *,
    uploads_dir: Path | None = None,
) -> None:
    root = uploads_dir or LOCAL_UPLOADS_DIR
    target = (root / storage_path).resolve()
    root_resolved = root.resolve()
    # Evita salir del directorio de subidas por path traversal
    if root_resolved in target.parents and target.is_file():
        target.unlink()


async def upload_media(
    db: Session,
    *,
    file: UploadFile,
    alt_text: str | None = None,
) -> Media:
    """Valida, convierte a WebP, almacena (Supabase o disco local) y registra la imagen."""
    settings = get_settings()
    # Leemos como máximo 1 byte por encima del límite para rechazar archivos enormes sin saturar RAM
    raw_bytes = await file.read(settings.media_max_size_bytes + 1)

    webp_bytes, width, height = convert_image_to_webp(
        raw_bytes,
        max_size_bytes=settings.media_max_size_bytes,
        quality=settings.media_webp_quality,
    )

    storage_path = _build_storage_path()
    if settings.supabase_storage_enabled:
        public_url = _upload_to_supabase_storage(storage_path, webp_bytes)
    else:
        public_url = _upload_to_local_disk(storage_path, webp_bytes)

    cleaned_alt = alt_text.strip() if alt_text and alt_text.strip() else None
    media = Media(
        url=public_url,
        storage_path=storage_path,
        alt_text=cleaned_alt,
        width=width,
        height=height,
    )
    db.add(media)
    db.commit()
    db.refresh(media)
    return media


def list_media(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 30,
) -> tuple[list[Media], int]:
    total = db.scalar(select(func.count(Media.id))) or 0
    stmt = (
        select(Media)
        .order_by(Media.created_at.desc(), Media.id.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(stmt).all()), total


def get_media_by_id(db: Session, media_id: int) -> Media:
    media = db.get(Media, media_id)
    if media is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Imagen con id {media_id} no encontrada.",
        )
    return media


def delete_media(db: Session, media_id: int) -> None:
    media = get_media_by_id(db, media_id)
    storage_path = media.storage_path
    is_remote = media.url.startswith("http") and "/uploads/" not in media.url

    db.delete(media)
    db.commit()

    settings = get_settings()
    if is_remote and settings.supabase_storage_enabled:
        _delete_from_supabase_storage(storage_path)
    else:
        _delete_from_local_disk(storage_path)
