"""Fixtures every test can ask for by name."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Connection, Engine, create_engine
from sqlalchemy.orm import Session

from bookshelf.api.deps import get_session
from bookshelf.config import Settings, get_settings
from bookshelf.main import create_app

PROJECT = Path(__file__).parents[1]
API_KEY = "key-for-tests"


@pytest.fixture(scope="session")
def settings() -> Settings:
    """The normal settings, but pointing at the test database."""
    settings = Settings(
        _env_file=PROJECT / ".env", db_name="bookshelf_test", api_key=SecretStr(API_KEY)
    )
    assert settings.db_name.endswith("_test"), "tests must never touch a real database"
    return settings


@pytest.fixture(scope="session")
def engine(settings: Settings) -> Iterator[Engine]:
    """Bring the test database to the newest migration, once per test run."""
    engine = create_engine(settings.database_url)
    alembic_config = Config(PROJECT / "alembic.ini")
    with engine.begin() as connection:
        alembic_config.attributes["connection"] = connection
        command.upgrade(alembic_config, "head")
    yield engine
    engine.dispose()


@pytest.fixture
def connection(engine: Engine) -> Iterator[Connection]:
    """One outer transaction per test. It is always rolled back, so every test starts empty."""
    with engine.connect() as connection:
        outer = connection.begin()
        yield connection
        outer.rollback()


def open_session(connection: Connection) -> Session:
    """With create_savepoint, commit() only ends a savepoint inside the outer transaction."""
    return Session(connection, join_transaction_mode="create_savepoint")


@pytest.fixture
def session(connection: Connection) -> Iterator[Session]:
    """For tests that call repositories directly."""
    with open_session(connection) as session:
        yield session


@pytest.fixture
def client(settings: Settings, connection: Connection) -> Iterator[TestClient]:
    """The real app with test settings, on the connection that is rolled back afterwards."""

    def session_for_one_request() -> Iterator[Session]:
        # A new session per request, as in production. Sharing one would hide a missing commit.
        with open_session(connection) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_session] = session_for_one_request
    with TestClient(app, headers={"X-API-Key": API_KEY}) as client:
        yield client


@pytest.fixture
def dune(client: TestClient) -> dict:
    """A book that is already in the library."""
    response = client.post(
        "/v1/books",
        json={"isbn": "9780441013593", "title": "Dune", "author": "Frank Herbert", "year": 1965},
    )
    assert response.status_code == 201, response.text
    return response.json()
