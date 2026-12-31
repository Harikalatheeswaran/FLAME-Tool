"""Loan: borrow, return, read."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from bookshelf.schemas.common import Text


class LoanCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    borrower: Annotated[Text, Field(min_length=1, max_length=100)]
    days: Annotated[int, Field(ge=1, le=60)] = 14


class LoanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    book_id: int
    borrower: str
    borrowed_at: datetime
    due_on: date
    returned_at: datetime | None


class LoanReturned(BaseModel):
    loan: LoanRead
    late_fee: Decimal
