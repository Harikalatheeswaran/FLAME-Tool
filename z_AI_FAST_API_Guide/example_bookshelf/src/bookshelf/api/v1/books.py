"""/v1/books"""

from typing import Annotated

from fastapi import APIRouter, Path, Query, Request, Response, status

from bookshelf.api.deps import SessionDep
from bookshelf.db.models import Book, Loan
from bookshelf.repositories import books as books_repository
from bookshelf.schemas.books import BookCreate, BookRead, BookUpdate
from bookshelf.schemas.common import ErrorResponse, Page, Text
from bookshelf.schemas.loans import LoanCreate, LoanRead
from bookshelf.services import books, loans

router = APIRouter(prefix="/books", tags=["books"])

# PostgreSQL's integer ends at 2,147,483,647. Without `le`, a larger id would be a 500.
BookId = Annotated[int, Path(ge=1, le=2_147_483_647)]
NOT_FOUND = {404: {"model": ErrorResponse}}
CONFLICT = {409: {"model": ErrorResponse}}


@router.get("", response_model=Page[BookRead])
def list_books(
    session: SessionDep,
    author: Annotated[Text | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, object]:
    items, total = books_repository.list_page(session, author=author, limit=limit, offset=offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.post(
    "", response_model=BookRead, status_code=status.HTTP_201_CREATED, responses={**CONFLICT}
)
def create_book(
    data: BookCreate, session: SessionDep, request: Request, response: Response
) -> Book:
    book = books.create_book(session, data)
    response.headers["Location"] = str(request.url_for("get_book", book_id=book.id).path)
    return book


@router.get("/{book_id}", response_model=BookRead, responses={**NOT_FOUND})
def get_book(book_id: BookId, session: SessionDep) -> Book:
    return books.get_book(session, book_id)


@router.patch("/{book_id}", response_model=BookRead, responses={**NOT_FOUND})
def update_book(book_id: BookId, data: BookUpdate, session: SessionDep) -> Book:
    return books.update_book(session, book_id, data)


@router.delete(
    "/{book_id}", status_code=status.HTTP_204_NO_CONTENT, responses={**NOT_FOUND, **CONFLICT}
)
def delete_book(book_id: BookId, session: SessionDep) -> None:
    books.delete_book(session, book_id)


@router.post(
    "/{book_id}/loans",
    response_model=LoanRead,
    status_code=status.HTTP_201_CREATED,
    responses={**NOT_FOUND, **CONFLICT},
)
def borrow_book(book_id: BookId, data: LoanCreate, session: SessionDep) -> Loan:
    return loans.borrow_book(session, book_id, data)
