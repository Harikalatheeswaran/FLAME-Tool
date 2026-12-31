"""Dependencies: things FastAPI prepares before it calls an endpoint."""

import secrets
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from bookshelf.config import Settings, get_settings

SettingsDep = Annotated[Settings, Depends(get_settings, scope="lifespan")]


def get_engine(settings: SettingsDep) -> Iterator[Engine]:
    """One engine, and so one connection pool, from startup to shutdown."""
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


EngineDep = Annotated[Engine, Depends(get_engine, scope="lifespan")]


def get_session(engine: EngineDep) -> Iterator[Session]:
    """One session per request. Leaving the with block rolls back what was not committed."""
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]

api_key_header = APIKeyHeader(name="X-API-Key")


def require_api_key(
    key: Annotated[str, Security(api_key_header)],
    settings: SettingsDep,
) -> None:
    expected = settings.api_key.get_secret_value()
    # compare_digest takes the same time wherever the first difference is.
    if not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "APIKey"},
        )
