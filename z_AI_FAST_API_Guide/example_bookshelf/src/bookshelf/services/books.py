"""What the library can do with books."""

from psycopg import errors as pg_errors
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from bookshelf.db.models import Book
from bookshelf.errors import ConflictError, NotFoundError
from bookshelf.repositories import books
from bookshelf.schemas.books import BookCreate, BookUpdate


def get_book(session: Session, book_id: int) -> Book:
    book = books.get(session, book_id)
    if book is None:
        raise NotFoundError("book_not_found", f"There is no book with id {book_id}")
    return book


def create_book(session: Session, data: BookCreate) -> Book:
    book = Book(**data.model_dump())
    books.add(session, book)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if isinstance(exc.orig, pg_errors.UniqueViolation):
            message = f"A book with ISBN {data.isbn} already exists"
            raise ConflictError("isbn_exists", message) from exc
        raise
    return book


def update_book(session: Session, book_id: int, data: BookUpdate) -> Book:
    book = get_book(session, book_id)
    for name, value in data.model_dump().items():  # MISSING fields are not in the dump
        setattr(book, name, value)
    session.commit()
    return book


def delete_book(session: Session, book_id: int) -> None:
    book = get_book(session, book_id)
    books.delete(session, book)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if isinstance(exc.orig, (pg_errors.ForeignKeyViolation, pg_errors.RestrictViolation)):
            message = f"Book {book_id} has loans, so it cannot be deleted"
            raise ConflictError("book_has_loans", message) from exc
        raise
