from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.subscribers.service import normalize_and_validate_email


class SubscriberCreate(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_and_validate_email(value)


class SubscriberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    confirmed: bool
    created_at: datetime


class SubscriberListResponse(BaseModel):
    items: list[SubscriberRead]
    total: int
    skip: int
    limit: int
