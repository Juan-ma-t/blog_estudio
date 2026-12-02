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
from app.modules.categories.router import router as categories_router
from app.modules.posts.router import router as posts_router
from app.modules.seo.router import router as seo_router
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
    version="0.2.0",
)

app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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


app.mount(
    "/static",
    CachedStaticFiles(directory=str(STATIC_DIR)),
    name="static",
)

app.include_router(categories_router)
app.include_router(posts_router)
app.include_router(seo_router)
app.include_router(web_router)
