from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _validate_optional_http_url(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
        raise ValueError("La URL debe comenzar con https:// o http://.")
    return cleaned


class DonationLink(BaseModel):
    platform: str
    label: str
    description: str
    url: str


class DonationSettingsUpdate(BaseModel):
    enabled: bool = False
    kofi_url: str | None = Field(default=None, max_length=500)
    buymeacoffee_url: str | None = Field(default=None, max_length=500)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("kofi_url", "buymeacoffee_url")
    @classmethod
    def validate_urls(cls, value: str | None) -> str | None:
        return _validate_optional_http_url(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class DonationSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    enabled: bool
    kofi_url: str | None
    buymeacoffee_url: str | None
    description: str | None
    updated_at: datetime | None = None
