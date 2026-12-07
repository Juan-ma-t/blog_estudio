from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.models import AdminUser
from app.modules.auth.service import get_current_admin
from app.modules.posts import service
from app.modules.posts.models import PostStatus
from app.modules.posts.schemas import (
    PostCreate,
    PostListResponse,
    PostRead,
    PostUpdate,
)

router = APIRouter(
    prefix="/api/posts",
    tags=["posts"],
    dependencies=[Depends(get_current_admin)],
)


@router.get("", response_model=PostListResponse)
def list_posts(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    post_status: PostStatus | None = Query(default=None, alias="status"),
    category_id: int | None = Query(default=None, gt=0),
    category_slug: str | None = Query(default=None, min_length=1),
    q: str | None = Query(default=None, min_length=1, max_length=200),
    db: Session = Depends(get_db),
) -> PostListResponse:
    items, total = service.list_posts(
        db,
        skip=skip,
        limit=limit,
        post_status=post_status,
        category_id=category_id,
        category_slug=category_slug,
        search=q,
    )
    return PostListResponse(
        items=[PostRead.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/slug/{slug}", response_model=PostRead)
def get_post_by_slug(
    slug: str,
    db: Session = Depends(get_db),
) -> PostRead:
    return service.get_post_by_slug(db, slug)


@router.get("/{post_id}", response_model=PostRead)
def get_post(
    post_id: int,
    db: Session = Depends(get_db),
) -> PostRead:
    return service.get_post_by_id(db, post_id)


@router.post(
    "",
    response_model=PostRead,
    status_code=status.HTTP_201_CREATED,
)
def create_post(
    payload: PostCreate,
    current_user: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> PostRead:
    return service.create_post(db, payload, author_id=current_user.id)


@router.put("/{post_id}", response_model=PostRead)
@router.patch("/{post_id}", response_model=PostRead)
def update_post(
    post_id: int,
    payload: PostUpdate,
    db: Session = Depends(get_db),
) -> PostRead:
    return service.update_post(db, post_id, payload)


@router.post("/{post_id}/publish", response_model=PostRead)
def publish_post(
    post_id: int,
    db: Session = Depends(get_db),
) -> PostRead:
    return service.publish_post(db, post_id)


@router.post("/{post_id}/unpublish", response_model=PostRead)
def unpublish_post(
    post_id: int,
    db: Session = Depends(get_db),
) -> PostRead:
    return service.unpublish_post(db, post_id)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
) -> Response:
    service.delete_post(db, post_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
