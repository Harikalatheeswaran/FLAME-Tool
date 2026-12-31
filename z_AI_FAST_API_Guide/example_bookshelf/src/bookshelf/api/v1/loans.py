"""/v1/loans"""

from typing import Annotated

from fastapi import APIRouter, Path

from bookshelf.api.deps import SessionDep
from bookshelf.schemas.common import ErrorResponse
from bookshelf.schemas.loans import LoanReturned
from bookshelf.services import loans

router = APIRouter(prefix="/loans", tags=["loans"])


@router.post(
    "/{loan_id}/return",
    response_model=LoanReturned,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def return_book(
    loan_id: Annotated[int, Path(ge=1, le=2_147_483_647)], session: SessionDep
) -> dict[str, object]:
    loan, fee = loans.return_book(session, loan_id)
    return {"loan": loan, "late_fee": fee}
