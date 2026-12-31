"""Diagnostics for the whole API. These tests also cover endpoints that are added later.

They read the list of endpoints from the OpenAPI document, the same one that /docs shows.
"""

import re

import pytest
from fastapi.testclient import TestClient

from bookshelf.api.deps import get_session
from bookshelf.config import Settings, get_settings
from bookshelf.main import create_app

pytestmark = pytest.mark.db

PUBLIC = {"/health", "/ready"}
ENDPOINTS = [
    (method.upper(), path)
    for path, operations in create_app().openapi()["paths"].items()
    for method in operations
]
PROTECTED = [(method, path) for method, path in ENDPOINTS if path not in PUBLIC]


def with_numbers(path: str) -> str:
    """Turn /v1/books/{book_id} into /v1/books/999999."""
    return re.sub(r"{\w+}", "999999", path)


def test_there_are_endpoints_to_check() -> None:
    """Without this, an empty list would make every test below pass by doing nothing."""
    assert len(PROTECTED) >= 7


@pytest.mark.parametrize("path", sorted(PUBLIC))
def test_public_endpoints_work_without_a_key(client: TestClient, path: str) -> None:
    del client.headers["X-API-Key"]
    assert client.get(path).status_code == 200


@pytest.mark.parametrize(("method", "path"), PROTECTED)
@pytest.mark.parametrize("key", [None, "wrong"])
def test_every_v1_endpoint_needs_the_key(
    client: TestClient, method: str, path: str, key: str | None
) -> None:
    del client.headers["X-API-Key"]
    headers = {} if key is None else {"X-API-Key": key}
    assert client.request(method, with_numbers(path), headers=headers).status_code == 401


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
def test_no_endpoint_crashes_on_an_empty_request(
    client: TestClient, method: str, path: str
) -> None:
    """404 and 422 are good answers here. A 500 would raise and show the traceback."""
    assert client.request(method, with_numbers(path)).status_code < 500


def test_without_a_database_it_is_alive_but_not_ready(settings: Settings) -> None:
    app = create_app()
    nobody_listens_here = settings.model_copy(update={"db_port": 1})
    app.dependency_overrides[get_settings] = lambda: nobody_listens_here
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503


def test_a_bug_becomes_a_500_that_hides_the_details(settings: Settings) -> None:
    def broken_session() -> None:
        raise RuntimeError("secret detail")

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_session] = broken_session
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/ready")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret" not in response.text
