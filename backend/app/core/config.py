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

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
