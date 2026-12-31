"""Borrowing and returning."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from bookshelf.db.models import Loan
from bookshelf.domain.fees import late_fee
from bookshelf.errors import ConflictError, NotFoundError
from bookshelf.repositories import books, loans
from bookshelf.schemas.loans import LoanCreate


def borrow_book(session: Session, book_id: int, data: LoanCreate) -> Loan:
    # Lock the book first. Two people asking for the last copy at the same moment are then
    # handled one after the other, so the second one sees that nothing is left.
    book = books.get_for_update(session, book_id)
    if book is None:
        raise NotFoundError("book_not_found", f"There is no book with id {book_id}")
    if loans.count_open(session, book_id) >= book.copies:
        raise ConflictError("no_copy_available", f"All copies of book {book_id} are on loan")

    due_on = datetime.now(UTC).date() + timedelta(days=data.days)
    loan = Loan(book_id=book_id, borrower=data.borrower, due_on=due_on)
    loans.add(session, loan)
    session.commit()
    return loan


def return_book(session: Session, loan_id: int) -> tuple[Loan, Decimal]:
    loan = loans.get_for_update(session, loan_id)
    if loan is None:
        raise NotFoundError("loan_not_found", f"There is no loan with id {loan_id}")
    if loan.returned_at is not None:
        raise ConflictError("already_returned", f"Loan {loan_id} was already returned")

    now = datetime.now(UTC)
    fee = late_fee(loan.due_on, now.date())
    loan.returned_at = now
    session.commit()
    return loan, fee
