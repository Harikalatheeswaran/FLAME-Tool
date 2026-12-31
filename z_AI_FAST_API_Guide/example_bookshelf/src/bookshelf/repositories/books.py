"""Queries on the book table."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bookshelf.db.models import Book


def get(session: Session, book_id: int) -> Book | None:
    return session.get(Book, book_id)


def get_for_update(session: Session, book_id: int) -> Book | None:
    """Like get, but other transactions must wait before they can lock or change this row."""
    return session.scalar(select(Book).where(Book.id == book_id).with_for_update())


def list_page(
    session: Session, *, author: str | None, limit: int, offset: int
) -> tuple[list[Book], int]:
    """Return one page of books, and how many books there are on all pages together."""
    query = select(Book)
    if author is not None:
        query = query.where(Book.author == author)

    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    # Without order_by, PostgreSQL may return rows in any order and pages could overlap.
    page = session.scalars(query.order_by(Book.id).limit(limit).offset(offset)).all()
    return list(page), total


def add(session: Session, book: Book) -> None:
    session.add(book)


def delete(session: Session, book: Book) -> None:
    session.delete(book)
