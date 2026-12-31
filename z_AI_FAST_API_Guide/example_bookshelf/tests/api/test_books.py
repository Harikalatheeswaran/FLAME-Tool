"""API tests: send HTTP, check the status code and the JSON."""

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.db

NEW_BOOK = {"isbn": "9780553293357", "title": "Foundation", "author": "Isaac Asimov", "year": 1951}


def test_create_returns_201_and_a_location_that_works(client: TestClient) -> None:
    response = client.post("/v1/books", json=NEW_BOOK)

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Foundation"
    assert body["copies"] == 1  # the default was filled in
    assert client.get(response.headers["Location"]).json() == body


def test_create_twice_returns_409(client: TestClient, dune: dict) -> None:
    response = client.post("/v1/books", json={**NEW_BOOK, "isbn": dune["isbn"]})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "isbn_exists"
    # The failed insert must not have broken the session: the API still works.
    assert client.get("/v1/books").json()["total"] == 1


@pytest.mark.parametrize(
    ("change", "bad_field"),
    [
        ({"isbn": "123"}, "body.isbn"),
        ({"title": ""}, "body.title"),
        ({"year": "soon"}, "body.year"),
        ({"copies": -1}, "body.copies"),
        ({"colour": "red"}, "body.colour"),
        ({"title": "zero \x00 byte"}, "body.title"),
    ],
)
def test_create_with_bad_data_returns_422(client: TestClient, change: dict, bad_field: str) -> None:
    response = client.post("/v1/books", json={**NEW_BOOK, **change})

    assert response.status_code == 422
    assert list(response.json()["error"]["fields"]) == [bad_field]


def test_get_unknown_book_returns_404(client: TestClient) -> None:
    response = client.get("/v1/books/999999")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "book_not_found", "message": "There is no book with id 999999"}
    }


def test_list_is_paginated(client: TestClient, dune: dict) -> None:
    client.post("/v1/books", json=NEW_BOOK)

    first = client.get("/v1/books", params={"limit": 1}).json()
    second = client.get("/v1/books", params={"limit": 1, "offset": 1}).json()
    past_the_end = client.get("/v1/books", params={"limit": 1, "offset": 2}).json()

    assert first["total"] == second["total"] == 2
    assert [first["items"][0]["title"], second["items"][0]["title"]] == ["Dune", "Foundation"]
    assert past_the_end["items"] == []


@pytest.mark.parametrize("limit", [0, 101])
def test_list_rejects_limits_outside_the_range(client: TestClient, limit: int) -> None:
    assert client.get("/v1/books", params={"limit": limit}).status_code == 422


def test_patch_changes_only_what_was_sent(client: TestClient, dune: dict) -> None:
    url = f"/v1/books/{dune['id']}"

    response = client.patch(url, json={"copies": 3})

    assert response.status_code == 200
    assert response.json() == {**dune, "copies": 3}
    assert client.get(url).json() == response.json()  # a new session sees it: it was committed


def test_patch_with_null_returns_422(client: TestClient, dune: dict) -> None:
    assert client.patch(f"/v1/books/{dune['id']}", json={"title": None}).status_code == 422


def test_delete_returns_204_then_404(client: TestClient, dune: dict) -> None:
    url = f"/v1/books/{dune['id']}"

    assert client.delete(url).status_code == 204
    assert client.delete(url).status_code == 404


def test_borrow_return_and_borrow_again(client: TestClient, dune: dict) -> None:
    loans_url = f"/v1/books/{dune['id']}/loans"

    loan = client.post(loans_url, json={"borrower": "Ada"})
    assert loan.status_code == 201
    second = client.post(loans_url, json={"borrower": "Alan"})
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "no_copy_available"

    return_url = f"/v1/loans/{loan.json()['id']}/return"
    returned = client.post(return_url)
    assert returned.status_code == 200
    assert returned.json()["late_fee"] == "0.00"
    assert client.post(return_url).status_code == 409

    assert client.post(loans_url, json={"borrower": "Alan"}).status_code == 201


def test_delete_book_with_loans_returns_409(client: TestClient, dune: dict) -> None:
    client.post(f"/v1/books/{dune['id']}/loans", json={"borrower": "Ada"})

    response = client.delete(f"/v1/books/{dune['id']}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "book_has_loans"
