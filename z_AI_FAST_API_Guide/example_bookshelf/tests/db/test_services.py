"""Services with a real database, but without HTTP."""

import pytest
from sqlalchemy.orm import Session

from bookshelf.errors import ConflictError
from bookshelf.repositories import books
from bookshelf.schemas.books import BookCreate
from bookshelf.services.books import create_book

pytestmark = pytest.mark.db


def test_a_duplicate_leaves_the_session_usable(session: Session) -> None:
    """A request throws its session away, but a worker or a script goes on using it."""
    data = BookCreate(isbn="9780441013593", title="Dune", author="Frank Herbert", year=1965)
    create_book(session, data)

    with pytest.raises(ConflictError) as caught:
        create_book(session, data)

    assert caught.value.code == "isbn_exists"
    _, total = books.list_page(session, author=None, limit=10, offset=0)
    assert total == 1
