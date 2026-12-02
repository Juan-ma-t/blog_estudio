from datetime import datetime

from pydantic import BaseModel, ConfigDict, computed_field


class MediaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    alt_text: str | None
    width: int
    height: int
    created_at: datetime

    @computed_field
    @property
    def markdown(self) -> str:
        """Enlace Markdown listo para pegar en el editor de artículos."""
        alt = (self.alt_text or "").replace("]", "").strip()
        return f"![{alt}]({self.url})"


class MediaListResponse(BaseModel):
    items: list[MediaRead]
    total: int
    skip: int
    limit: int
