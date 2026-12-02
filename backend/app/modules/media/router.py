from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.service import get_current_admin
from app.modules.media import service
from app.modules.media.schemas import MediaListResponse, MediaRead

router = APIRouter(
    prefix="/api/media",
    tags=["media"],
    dependencies=[Depends(get_current_admin)],
)


@router.get("", response_model=MediaListResponse)
def list_media(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
) -> MediaListResponse:
    items, total = service.list_media(db, skip=skip, limit=limit)
    return MediaListResponse(
        items=[MediaRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post(
    "",
    response_model=MediaRead,
    status_code=status.HTTP_201_CREATED,
)
async def upload_media(
    file: UploadFile = File(...),
    alt_text: str | None = Form(default=None, max_length=300),
    db: Session = Depends(get_db),
) -> MediaRead:
    media = await service.upload_media(db, file=file, alt_text=alt_text)
    return MediaRead.model_validate(media)


@router.delete("/{media_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_media(
    media_id: int,
    db: Session = Depends(get_db),
) -> Response:
    service.delete_media(db, media_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
