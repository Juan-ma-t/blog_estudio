from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.core.security import create_access_token, login_rate_limiter
from app.main import app

# Asegura que todos los modelos estén registrados en Base.metadata
from app.modules.auth import models as auth_models  # noqa: F401
from app.modules.auth.service import upsert_single_admin
from app.modules.categories import models as categories_models  # noqa: F401
from app.modules.donations import models as donations_models  # noqa: F401
from app.modules.media import models as media_models  # noqa: F401
from app.modules.posts import models as posts_models  # noqa: F401
from app.modules.subscribers import models as subscribers_models  # noqa: F401

TEST_ADMIN_EMAIL = "autor@blog.local"
TEST_ADMIN_PASSWORD = "PasswordSegura123!"


@pytest.fixture(scope="session")
def db_engine() -> Generator[Engine, None, None]:
    settings = get_settings()
    test_url = settings.test_database_url
    db_name = make_url(test_url).database or ""
    if "test" not in db_name.lower():
        raise RuntimeError(
            f"Por seguridad, TEST_DATABASE_URL debe apuntar a una base de pruebas "
            f"(recibido: '{db_name}')."
        )

    engine = create_engine(test_url, pool_pre_ping=True)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def db_session(db_engine: Engine) -> Generator[Session, None, None]:
    TestingSessionLocal = sessionmaker(
        bind=db_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


def _cleanup_test_state(db_engine: Engine) -> None:
    app.dependency_overrides.clear()
    login_rate_limiter.clear_all()
    with db_engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE donation_settings, subscribers, media, admin_users, "
                "post_slug_redirects, posts, categories RESTART IDENTITY CASCADE"
            )
        )


@pytest.fixture()
def anon_client(db_engine: Engine) -> Generator[TestClient, None, None]:
    """Cliente HTTP sin autenticación (útil para probar 401, login y rutas públicas)."""
    TestingSessionLocal = sessionmaker(
        bind=db_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    with TestingSessionLocal() as seed_db:
        upsert_single_admin(
            seed_db,
            email=TEST_ADMIN_EMAIL,
            password=TEST_ADMIN_PASSWORD,
        )

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        _cleanup_test_state(db_engine)


@pytest.fixture()
def client(db_engine: Engine) -> Generator[TestClient, None, None]:
    """Cliente HTTP autenticado con JWT real del usuario administrador de pruebas."""
    TestingSessionLocal = sessionmaker(
        bind=db_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    with TestingSessionLocal() as seed_db:
        admin = upsert_single_admin(
            seed_db,
            email=TEST_ADMIN_EMAIL,
            password=TEST_ADMIN_PASSWORD,
        )
        token, _ = create_access_token(str(admin.id))

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(
            app,
            headers={"Authorization": f"Bearer {token}"},
        ) as test_client:
            yield test_client
    finally:
        _cleanup_test_state(db_engine)
