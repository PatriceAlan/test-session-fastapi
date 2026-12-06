from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import test_session_fastapi.database  # noqa: F401 - enregistre PRAGMA foreign_keys=ON
import test_session_fastapi.models  # noqa: F401 - enregistre les tables SQLModel
from test_session_fastapi.database import get_db
from test_session_fastapi.main import app


@pytest.fixture(name="db_session")
def db_session_fixture() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    SQLModel.metadata.drop_all(engine)


@pytest.fixture(name="client")
def client_fixture(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[TestClient, None, None]:
    def get_db_override() -> Generator[Session, None, None]:
        yield db_session

    monkeypatch.setattr(
        "test_session_fastapi.main.create_db_and_tables", lambda: None
    )
    app.dependency_overrides[get_db] = get_db_override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()