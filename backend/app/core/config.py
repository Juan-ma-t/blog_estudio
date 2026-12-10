import os
from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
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
    admin_panel_url: str = "http://localhost:8080"

    database_url: str = (
        "postgresql+psycopg://blog_user:blog_password@localhost:5433/blog_dev"
    )
    test_database_url: str = (
        "postgresql+psycopg://blog_user:blog_password@localhost:5433/blog_test"
    )

    cors_origins: str = "http://localhost:3000,http://localhost:8080"

    # Autenticación JWT y rate limiting de login (Fase 3)
    jwt_secret_key: str = "cambiar-este-secreto-en-env-minimo-32-caracteres"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24 horas
    login_rate_limit_attempts: int = 5
    login_rate_limit_window_seconds: int = 300  # 5 minutos

    # Supabase Storage y límites de subida de imágenes (Fase 3)
    # Si SUPABASE_URL o SUPABASE_SERVICE_ROLE_KEY están vacíos, usa respaldo local en backend/uploads/
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "blog-media"
    media_max_size_mb: int = 5
    media_webp_quality: int = 85

    # Donaciones externas (Fase 5 — dejar vacías si todavía no tienes enlace)
    donation_kofi_url: str = ""
    donation_buymeacoffee_url: str = ""

    # Comentarios con Giscus (opcional: se activa automáticamente al completar los 4 campos)
    giscus_repo: str = ""
    giscus_repo_id: str = ""
    giscus_category: str = ""
    giscus_category_id: str = ""
    giscus_mapping: str = "pathname"
    giscus_theme: str = "light"
    giscus_lang: str = "es"

    # Cloudflare Web Analytics (opcional, sin cookies: pegar el token del beacon)
    cloudflare_web_analytics_token: str = ""

    @model_validator(mode="after")
    def _resolve_site_url(self) -> "Settings":
        """Si SITE_URL está vacío en Render, usa automáticamente RENDER_EXTERNAL_URL."""
        if not self.site_url.strip():
            render_url = os.environ.get("RENDER_EXTERNAL_URL", "").strip()
            self.site_url = render_url.rstrip("/") if render_url else "http://localhost:8000"
        else:
            self.site_url = self.site_url.strip().rstrip("/")
        return self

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

    @property
    def supabase_storage_enabled(self) -> bool:
        return bool(
            self.supabase_url.strip()
            and self.supabase_service_role_key.strip()
            and self.supabase_storage_bucket.strip()
        )

    @property
    def cloudflare_web_analytics_enabled(self) -> bool:
        return bool(self.cloudflare_web_analytics_token.strip())

    @property
    def media_max_size_bytes(self) -> int:
        return self.media_max_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
