from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.posts.models import PostStatus


class CategorySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str


class AuthorSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class PostSource(BaseModel):
    """Fuente o referencia bibliográfica asociada a un artículo de estudio."""

    title: str = Field(..., min_length=1, max_length=300)
    url: str | None = Field(default=None, max_length=2048)
    note: str | None = Field(default=None, max_length=300)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El título de la fuente no puede estar vacío.")
        return cleaned

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("La URL de la fuente debe empezar por https:// o http://.")
        return cleaned

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class PostBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    excerpt: str | None = Field(default=None, max_length=500)
    content_md: str = Field(default="")
    cover_image_url: str | None = Field(default=None, max_length=2048)
    cover_image_alt: str | None = Field(default=None, max_length=300)
    status: PostStatus = Field(default=PostStatus.DRAFT)
    meta_title: str | None = Field(default=None, max_length=200)
    meta_description: str | None = Field(default=None, max_length=320)
    sources: list[PostSource] = Field(default_factory=list)
    category_id: int | None = Field(default=None, gt=0)
    published_at: datetime | None = Field(default=None)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El título del post no puede estar vacío.")
        return cleaned


class PostCreate(PostBase):
    slug: str | None = Field(default=None, min_length=1, max_length=220)


class PostUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    slug: str | None = Field(default=None, min_length=1, max_length=220)
    excerpt: str | None = Field(default=None, max_length=500)
    content_md: str | None = Field(default=None)
    cover_image_url: str | None = Field(default=None, max_length=2048)
    cover_image_alt: str | None = Field(default=None, max_length=300)
    status: PostStatus | None = Field(default=None)
    meta_title: str | None = Field(default=None, max_length=200)
    meta_description: str | None = Field(default=None, max_length=320)
    sources: list[PostSource] | None = Field(default=None)
    category_id: int | None = Field(default=None, gt=0)
    published_at: datetime | None = Field(default=None)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El título del post no puede estar vacío.")
        return cleaned


class PostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    slug: str
    excerpt: str | None
    content_md: str
    cover_image_url: str | None
    cover_image_alt: str | None
    status: PostStatus
    reading_time_min: int
    meta_title: str | None
    meta_description: str | None
    sources: list[PostSource] = Field(default_factory=list)
    published_at: datetime | None
    category_id: int | None
    category: CategorySummary | None
    author_id: int | None = None
    author: AuthorSummary | None = None
    created_at: datetime
    updated_at: datetime


class PostListResponse(BaseModel):
    items: list[PostRead]
    total: int
    skip: int
    limit: int
