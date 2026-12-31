"""Integration tests: do the queries and the constraints do what we think?"""

from datetime import date

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from bookshelf.db.models import Base, Book, Loan
from bookshelf.repositories import books, loans

pytestmark = pytest.mark.db


def make_book(number: int, author: str = "Someone") -> Book:
    return Book(
        isbn=f"{number:013}", title=f"Book {number}", author=author, year=2000, copies=1, details={}
    )


def test_migrations_and_models_agree(engine: Engine) -> None:
    """Fails when somebody changes models.py and forgets the migration."""
    with engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []


def test_list_page_filters_counts_and_orders(session: Session) -> None:
    session.add_all([make_book(1, "Le Guin"), make_book(2, "Asimov"), make_book(3, "Le Guin")])
    session.flush()

    page, total = books.list_page(session, author="Le Guin", limit=1, offset=1)

    assert total == 2
    assert [book.title for book in page] == ["Book 3"]


def test_database_refuses_a_negative_number_of_copies(session: Session) -> None:
    book = make_book(1)
    book.copies = -1
    session.add(book)
    with pytest.raises(IntegrityError, match="ck_book_copies_not_negative"):
        session.flush()


def test_count_open_ignores_returned_loans(session: Session) -> None:
    book = make_book(1)
    session.add(book)
    session.flush()
    due = date(2027, 1, 15)
    returned = book.created_at
    session.add_all(
        [
            Loan(book_id=book.id, borrower="Ada", due_on=due),
            Loan(book_id=book.id, borrower="Alan", due_on=due, returned_at=returned),
        ]
    )
    session.flush()

    assert loans.count_open(session, book.id) == 1
