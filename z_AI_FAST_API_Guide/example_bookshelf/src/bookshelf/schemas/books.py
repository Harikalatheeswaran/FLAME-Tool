"""Book: create, change, read."""

from datetime import datetime
from typing import Annotated

from pydantic import MISSING, BaseModel, ConfigDict, Field

from bookshelf.schemas.common import Text

Isbn = Annotated[str, Field(pattern=r"^\d{13}$", examples=["9780441013593"])]
Title = Annotated[Text, Field(min_length=1, max_length=200)]
Author = Annotated[Text, Field(min_length=1, max_length=100)]
Year = Annotated[int, Field(ge=1450, le=2100)]
Copies = Annotated[int, Field(ge=0, le=1000)]
Details = dict[Text, Text | int | float | bool | None]


class BookCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    isbn: Isbn
    title: Title
    author: Author
    year: Year
    copies: Copies = 1
    details: Details = {}


class BookUpdate(BaseModel):
    """For PATCH. A field the client does not send stays MISSING and is left alone."""

    model_config = ConfigDict(extra="forbid")

    title: Title | MISSING = MISSING
    author: Author | MISSING = MISSING
    year: Year | MISSING = MISSING
    copies: Copies | MISSING = MISSING
    details: Details | MISSING = MISSING


class BookRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    isbn: str
    title: str
    author: str
    year: int
    copies: int
    details: Details
    created_at: datetime
