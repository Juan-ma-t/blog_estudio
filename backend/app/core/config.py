from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Configuración global del backend cargada desde variables de entorno o .env."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Blog de Estudios"
    app_env: str = "development"
    site_url: str = "http://localhost:8000"

    database_url: str = (
        "postgresql+psycopg://blog_user:blog_password@localhost:5433/blog_dev"
    )
    test_database_url: str = (
        "postgresql+psycopg://blog_user:blog_password@localhost:5433/blog_test"
    )

    cors_origins: str = "http://localhost:3000,http://localhost:8080"

    # Comentarios con Giscus (opcional: se activa automáticamente al completar los 4 campos)
    giscus_repo: str = ""
    giscus_repo_id: str = ""
    giscus_category: str = ""
    giscus_category_id: str = ""
    giscus_mapping: str = "pathname"
    giscus_theme: str = "light"
    giscus_lang: str = "es"

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def giscus_enabled(self) -> bool:
        return bool(
            self.giscus_repo.strip()
            and self.giscus_repo_id.strip()
            and self.giscus_category.strip()
            and self.giscus_category_id.strip()
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
