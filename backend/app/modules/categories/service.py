from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.utils import slugify
from app.modules.categories.models import Category
from app.modules.categories.schemas import CategoryCreate, CategoryUpdate


def list_categories(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 50,
) -> list[Category]:
    stmt = select(Category).order_by(Category.name.asc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_category_by_id(db: Session, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Categoría con id {category_id} no encontrada.",
        )
    return category


def get_category_by_slug(db: Session, slug: str) -> Category:
    stmt = select(Category).where(Category.slug == slug)
    category = db.scalar(stmt)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Categoría con slug '{slug}' no encontrada.",
        )
    return category


def create_category(db: Session, payload: CategoryCreate) -> Category:
    raw_slug = payload.slug if payload.slug is not None else payload.name
    normalized_slug = slugify(raw_slug)
    if not normalized_slug:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No se pudo generar un slug válido para la categoría.",
        )

    category = Category(
        name=payload.name,
        slug=normalized_slug,
        description=payload.description,
    )
    db.add(category)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una categoría con ese nombre o slug.",
        ) from None
    db.refresh(category)
    return category


def update_category(
    db: Session,
    category_id: int,
    payload: CategoryUpdate,
) -> Category:
    category = get_category_by_id(db, category_id)
    updates = payload.model_dump(exclude_unset=True)

    if "name" in updates:
        if updates["name"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El nombre de la categoría no puede ser nulo.",
            )
        category.name = updates["name"]

    if "slug" in updates:
        if updates["slug"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El slug de la categoría no puede ser nulo.",
            )
        normalized_slug = slugify(updates["slug"])
        if not normalized_slug:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El slug proporcionado no es válido.",
            )
        category.slug = normalized_slug

    if "description" in updates:
        category.description = updates["description"]

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una categoría con ese nombre o slug.",
        ) from None
    db.refresh(category)
    return category


def delete_category(db: Session, category_id: int) -> None:
    category = get_category_by_id(db, category_id)
    db.delete(category)
    db.commit()
