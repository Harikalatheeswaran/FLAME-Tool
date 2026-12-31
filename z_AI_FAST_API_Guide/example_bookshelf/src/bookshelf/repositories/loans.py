"""Queries on the loan table."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bookshelf.db.models import Loan


def get_for_update(session: Session, loan_id: int) -> Loan | None:
    return session.scalar(select(Loan).where(Loan.id == loan_id).with_for_update())


def count_open(session: Session, book_id: int) -> int:
    """How many copies of this book are out at the moment?"""
    query = (
        select(func.count())
        .select_from(Loan)
        .where(Loan.book_id == book_id, Loan.returned_at.is_(None))
    )
    return session.scalar(query) or 0


def add(session: Session, loan: Loan) -> None:
    session.add(loan)
