from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.utils import calculate_reading_time_min, slugify
from app.modules.categories.models import Category
from app.modules.posts.models import Post, PostSlugRedirect, PostStatus
from app.modules.posts.schemas import PostCreate, PostUpdate


def _ensure_category_exists(db: Session, category_id: int) -> None:
    if db.get(Category, category_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Categoría con id {category_id} no encontrada.",
        )


def _generate_unique_slug(db: Session, base_slug: str) -> str:
    """Garantiza un slug único agregando sufijos -2, -3, ... si ya existe."""
    candidate = base_slug
    suffix = 2
    while db.scalar(select(Post.id).where(Post.slug == candidate)) is not None:
        candidate = f"{base_slug}-{suffix}"
        suffix += 1
    return candidate


def list_posts(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 20,
    post_status: PostStatus | None = None,
    category_id: int | None = None,
    category_slug: str | None = None,
    search: str | None = None,
) -> tuple[list[Post], int]:
    stmt = select(Post).options(
        selectinload(Post.category),
        selectinload(Post.author),
    )
    count_stmt = select(func.count(Post.id))

    if post_status is not None:
        stmt = stmt.where(Post.status == post_status.value)
        count_stmt = count_stmt.where(Post.status == post_status.value)

    if category_id is not None:
        stmt = stmt.where(Post.category_id == category_id)
        count_stmt = count_stmt.where(Post.category_id == category_id)

    if category_slug is not None:
        stmt = stmt.join(Post.category).where(Category.slug == category_slug)
        count_stmt = count_stmt.join(Post.category).where(
            Category.slug == category_slug
        )

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        search_filter = or_(
            Post.title.ilike(pattern),
            Post.excerpt.ilike(pattern),
        )
        stmt = stmt.where(search_filter)
        count_stmt = count_stmt.where(search_filter)

    total = db.scalar(count_stmt) or 0
    stmt = (
        stmt.order_by(
            Post.published_at.desc().nulls_last(),
            Post.created_at.desc(),
            Post.id.desc(),
        )
        .offset(skip)
        .limit(limit)
    )
    items = list(db.scalars(stmt).all())
    return items, total


def get_post_by_id(db: Session, post_id: int) -> Post:
    stmt = (
        select(Post)
        .options(selectinload(Post.category), selectinload(Post.author))
        .where(Post.id == post_id)
    )
    post = db.scalar(stmt)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post con id {post_id} no encontrado.",
        )
    return post


def get_post_by_slug(db: Session, slug: str) -> Post:
    stmt = (
        select(Post)
        .options(selectinload(Post.category), selectinload(Post.author))
        .where(Post.slug == slug)
    )
    post = db.scalar(stmt)
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Post con slug '{slug}' no encontrado.",
        )
    return post


def create_post(
    db: Session,
    payload: PostCreate,
    *,
    author_id: int | None = None,
) -> Post:
    is_custom_slug = payload.slug is not None
    raw_slug = payload.slug if is_custom_slug else payload.title
    normalized_slug = slugify(raw_slug)
    if not normalized_slug:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No se pudo generar un slug válido para el post.",
        )

    # Si el slug se autogenera desde el título, garantizamos unicidad (-2, -3...).
    # Si el usuario envió un slug manual repetido, la restricción UNIQUE devolverá 409.
    final_slug = (
        normalized_slug
        if is_custom_slug
        else _generate_unique_slug(db, normalized_slug)
    )

    if payload.category_id is not None:
        _ensure_category_exists(db, payload.category_id)

    published_at = payload.published_at
    if payload.status == PostStatus.PUBLISHED and published_at is None:
        published_at = datetime.now(timezone.utc)

    post = Post(
        title=payload.title,
        slug=final_slug,
        excerpt=payload.excerpt,
        content_md=payload.content_md,
        cover_image_url=payload.cover_image_url,
        cover_image_alt=payload.cover_image_alt,
        status=payload.status.value,
        reading_time_min=calculate_reading_time_min(payload.content_md),
        meta_title=payload.meta_title,
        meta_description=payload.meta_description,
        sources=[s.model_dump(mode="json") for s in payload.sources],
        published_at=published_at,
        category_id=payload.category_id,
        author_id=author_id,
    )
    db.add(post)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un post con ese slug.",
        ) from None
    return get_post_by_id(db, post.id)


def update_post(db: Session, post_id: int, payload: PostUpdate) -> Post:
    post = get_post_by_id(db, post_id)
    updates = payload.model_dump(exclude_unset=True)

    if "title" in updates:
        if updates["title"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El título del post no puede ser nulo.",
            )
        post.title = updates["title"]

    if "slug" in updates:
        if updates["slug"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El slug del post no puede ser nulo.",
            )
        normalized_slug = slugify(updates["slug"])
        if not normalized_slug:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El slug proporcionado no es válido.",
            )
        if normalized_slug != post.slug:
            old_slug = post.slug
            post.slug = normalized_slug
            # Si el nuevo slug era una redirección vieja, la limpiamos para evitar bucles
            db.execute(
                delete(PostSlugRedirect).where(
                    PostSlugRedirect.old_slug == normalized_slug
                )
            )
            existing_redirect = db.scalar(
                select(PostSlugRedirect).where(
                    PostSlugRedirect.old_slug == old_slug
                )
            )
            if existing_redirect is None:
                db.add(PostSlugRedirect(old_slug=old_slug, post_id=post.id))
            else:
                existing_redirect.post_id = post.id

    if "excerpt" in updates:
        post.excerpt = updates["excerpt"]

    if "content_md" in updates:
        if updates["content_md"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El contenido del post no puede ser nulo.",
            )
        post.content_md = updates["content_md"]
        post.reading_time_min = calculate_reading_time_min(post.content_md)

    if "cover_image_url" in updates:
        post.cover_image_url = updates["cover_image_url"]

    if "cover_image_alt" in updates:
        post.cover_image_alt = updates["cover_image_alt"]

    if "meta_title" in updates:
        post.meta_title = updates["meta_title"]

    if "meta_description" in updates:
        post.meta_description = updates["meta_description"]

    if "sources" in updates:
        post.sources = (
            [s.model_dump(mode="json") for s in payload.sources]
            if payload.sources is not None
            else []
        )

    if "category_id" in updates:
        new_category_id = updates["category_id"]
        if new_category_id is not None:
            _ensure_category_exists(db, new_category_id)
        post.category_id = new_category_id

    if "published_at" in updates:
        post.published_at = updates["published_at"]

    if "status" in updates:
        if updates["status"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El estado del post no puede ser nulo.",
            )
        new_status = PostStatus(updates["status"])
        post.status = new_status.value
        if (
            new_status == PostStatus.PUBLISHED
            and post.published_at is None
            and "published_at" not in updates
        ):
            post.published_at = datetime.now(timezone.utc)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un post con ese slug.",
        ) from None
    return get_post_by_id(db, post.id)


def publish_post(db: Session, post_id: int) -> Post:
    """Publica un post y fija published_at si todavía no tenía fecha de publicación."""
    post = get_post_by_id(db, post_id)
    post.status = PostStatus.PUBLISHED.value
    if post.published_at is None:
        post.published_at = datetime.now(timezone.utc)
    db.commit()
    return get_post_by_id(db, post.id)


def unpublish_post(db: Session, post_id: int) -> Post:
    """Devuelve un post al estado borrador (draft)."""
    post = get_post_by_id(db, post_id)
    post.status = PostStatus.DRAFT.value
    post.published_at = None
    db.commit()
    return get_post_by_id(db, post.id)


def delete_post(db: Session, post_id: int) -> None:
    post = get_post_by_id(db, post_id)
    db.delete(post)
    db.commit()


# --- Consultas públicas y SEO (solo artículos publicados) ---


def list_published_posts(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 10,
    category_slug: str | None = None,
) -> tuple[list[Post], int]:
    """Lista únicamente artículos publicados, ordenados del más reciente al más antiguo."""
    return list_posts(
        db,
        skip=skip,
        limit=limit,
        post_status=PostStatus.PUBLISHED,
        category_slug=category_slug,
    )


def get_published_post_by_slug(db: Session, slug: str) -> Post | None:
    """Devuelve un artículo publicado por slug o None si no existe o sigue en borrador."""
    stmt = (
        select(Post)
        .options(selectinload(Post.category), selectinload(Post.author))
        .where(Post.slug == slug, Post.status == PostStatus.PUBLISHED.value)
    )
    return db.scalar(stmt)


def find_published_redirect_slug(db: Session, old_slug: str) -> str | None:
    """Busca si un slug antiguo tiene redirección 301 hacia un artículo publicado."""
    stmt = (
        select(Post.slug)
        .join(PostSlugRedirect, PostSlugRedirect.post_id == Post.id)
        .where(
            PostSlugRedirect.old_slug == old_slug,
            Post.status == PostStatus.PUBLISHED.value,
        )
    )
    return db.scalar(stmt)


def list_related_posts(
    db: Session,
    post: Post,
    *,
    limit: int = 3,
) -> list[Post]:
    """Devuelve artículos publicados de la misma categoría para enlazado interno SEO."""
    if post.category_id is None:
        return []
    stmt = (
        select(Post)
        .options(selectinload(Post.category))
        .where(
            Post.status == PostStatus.PUBLISHED.value,
            Post.category_id == post.category_id,
            Post.id != post.id,
        )
        .order_by(
            Post.published_at.desc().nulls_last(),
            Post.created_at.desc(),
        )
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def list_all_published_posts_for_seo(
    db: Session,
    *,
    limit: int | None = None,
) -> list[Post]:
    """Obtiene artículos publicados para generar sitemap.xml y rss.xml."""
    stmt = (
        select(Post)
        .options(selectinload(Post.category))
        .where(Post.status == PostStatus.PUBLISHED.value)
        .order_by(
            Post.published_at.desc().nulls_last(),
            Post.updated_at.desc(),
            Post.id.desc(),
        )
    )
    if limit is not None:
        stmt = stmt.limit(limit)
    return list(db.scalars(stmt).all())
