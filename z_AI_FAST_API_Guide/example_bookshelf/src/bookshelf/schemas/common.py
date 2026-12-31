"""Shapes shared by several endpoints."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel


def _without_nul(value: str) -> str:
    if "\x00" in value:
        raise ValueError("must not contain a NUL character")
    return value


# PostgreSQL cannot store the character with number 0. Without this check it would cause a 500.
Text = Annotated[str, AfterValidator(_without_nul)]


class Page[Item](BaseModel):
    """One page of a list, plus what the client needs to ask for the next one."""

    items: list[Item]
    total: int
    limit: int
    offset: int


class ErrorDetail(BaseModel):
    code: str
    message: str
    fields: dict[str, str] | None = None


class ErrorResponse(BaseModel):
    """Every error has this shape, except 413: FastAPI answers that one itself, as plain text."""

    error: ErrorDetail
