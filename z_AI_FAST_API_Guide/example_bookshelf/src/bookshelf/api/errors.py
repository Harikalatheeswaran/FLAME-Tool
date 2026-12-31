"""Turn every error into the same JSON shape: {"error": {"code", "message", "fields"}}."""

from collections.abc import Mapping
from http import HTTPStatus

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from bookshelf.errors import BookshelfError, ConflictError, NotFoundError
from bookshelf.schemas.common import ErrorDetail, ErrorResponse

STATUS_FOR_ERROR: dict[type[BookshelfError], int] = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
}


def _response(
    status_code: int, detail: ErrorDetail, headers: Mapping[str, str] | None = None
) -> JSONResponse:
    body = ErrorResponse(error=detail).model_dump(exclude_none=True)
    return JSONResponse(body, status_code=status_code, headers=headers)


def handle_bookshelf_error(request: Request, exc: BookshelfError) -> JSONResponse:
    detail = ErrorDetail(code=exc.code, message=exc.message)
    return _response(STATUS_FOR_ERROR[type(exc)], detail)


def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
    code = HTTPStatus(exc.status_code).phrase.lower().replace(" ", "_")
    detail = ErrorDetail(code=code, message=str(exc.detail))
    return _response(exc.status_code, detail, exc.headers)


def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = {".".join(str(part) for part in error["loc"]): error["msg"] for error in exc.errors()}
    detail = ErrorDetail(code="invalid_request", message="The request is not valid", fields=fields)
    return _response(status.HTTP_422_UNPROCESSABLE_CONTENT, detail)


def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    """A bug. The traceback goes to the log; the client only learns that it is not their fault."""
    detail = ErrorDetail(code="internal_error", message="Something went wrong on our side")
    return _response(status.HTTP_500_INTERNAL_SERVER_ERROR, detail)


def add_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(BookshelfError, handle_bookshelf_error)
    app.add_exception_handler(HTTPException, handle_http_exception)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
