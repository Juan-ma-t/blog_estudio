from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import Scope

from app.core.config import get_settings
from app.core.database import get_db
from app.modules.analytics.router import router as analytics_router
from app.modules.auth.router import router as auth_router
from app.modules.categories.router import router as categories_router
from app.modules.donations.router import (
    api_router as donations_api_router,
    public_router as donations_public_router,
)
from app.modules.media.router import router as media_router
from app.modules.media.service import LOCAL_UPLOADS_DIR
from app.modules.posts.router import router as posts_router
from app.modules.seo.router import router as seo_router
from app.modules.subscribers.router import (
    api_router as subscribers_api_router,
    public_router as subscribers_public_router,
)
from app.web.routes import STATIC_DIR, render_not_found_page, router as web_router


class CachedStaticFiles(StaticFiles):
    """Sirve archivos estáticos con Cache-Control para mejorar Core Web Vitals."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code == status.HTTP_200_OK:
            response.headers.setdefault(
                "Cache-Control",
                "public, max-age=86400",
            )
        return response


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
)

app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next) -> Response:
    """Agrega cabeceras estándar de seguridad y evita indexar /api en buscadores."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if request.url.path.startswith("/api"):
        response.headers.setdefault("X-Robots-Tag", "noindex, nofollow")
    return response


@app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> Response:
    # Las rutas de la API siempre devuelven JSON; las rutas públicas devuelven 404 en HTML
    if (
        exc.status_code == status.HTTP_404_NOT_FOUND
        and not request.url.path.startswith("/api")
    ):
        return render_not_found_page(request)
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )


@app.get("/api/health", tags=["health"])
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo conectar con la base de datos.",
        ) from None
    return {
        "status": "ok",
        "database": "connected",
        "environment": settings.app_env,
    }


LOCAL_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
app.mount(
    "/static",
    CachedStaticFiles(directory=str(STATIC_DIR)),
    name="static",
)
app.mount(
    "/uploads",
    CachedStaticFiles(directory=str(LOCAL_UPLOADS_DIR)),
    name="uploads",
)

app.include_router(auth_router)
app.include_router(analytics_router)
app.include_router(categories_router)
app.include_router(posts_router)
app.include_router(media_router)
app.include_router(subscribers_api_router)
app.include_router(subscribers_public_router)
app.include_router(donations_api_router)
app.include_router(donations_public_router)
app.include_router(seo_router)
app.include_router(web_router)
