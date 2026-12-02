from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app

# Asegura que todos los modelos estén registrados en Base.metadata
from app.modules.categories import models as categories_models  # noqa: F401
from app.modules.posts import models as posts_models  # noqa: F401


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
def client(db_engine: Engine) -> Generator[TestClient, None, None]:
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

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        with db_engine.begin() as conn:
            conn.execute(
                text(
                    "TRUNCATE TABLE post_slug_redirects, posts, categories "
                    "RESTART IDENTITY CASCADE"
                )
            )
