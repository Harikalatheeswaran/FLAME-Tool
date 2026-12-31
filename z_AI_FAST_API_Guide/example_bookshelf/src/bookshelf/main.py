"""Put the parts together. Start it with: uv run fastapi dev"""

from fastapi import APIRouter, Depends, FastAPI

from bookshelf.api import health
from bookshelf.api.deps import require_api_key
from bookshelf.api.errors import add_error_handlers
from bookshelf.api.v1 import books, loans


def create_app() -> FastAPI:
    app = FastAPI(title="Bookshelf API", version="0.1.0", max_body_size=1024 * 1024)
    add_error_handlers(app)

    # One line protects everything below /v1, including endpoints added later.
    v1 = APIRouter(prefix="/v1", dependencies=[Depends(require_api_key)])
    v1.include_router(books.router)
    v1.include_router(loans.router)

    app.include_router(health.router)
    app.include_router(v1)
    return app


app = create_app()
