"""Errors the business code can raise.

They know nothing about HTTP. api/errors.py decides which status code each one becomes.
"""


class BookshelfError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class NotFoundError(BookshelfError):
    """The thing the client asked for does not exist."""


class ConflictError(BookshelfError):
    """The request is valid, but it clashes with the current data."""
