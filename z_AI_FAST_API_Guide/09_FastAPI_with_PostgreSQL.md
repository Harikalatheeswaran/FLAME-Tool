# 09 · FastAPI with PostgreSQL: one request through all layers

> Prerequisites: [04 · Project structure](04_Project_Structure.md), [07 · SQLAlchemy explained](07_SQLAlchemy_Explained.md).
> Open the folder [example_bookshelf](example_bookshelf/README.md) next to this page.

**The question:** How do routers, services, repositories and the database work together in a real project?

**The short answer:** Follow one request. `POST /v1/books` passes seven files, and each of them does one thing. When you
can say what each one does, you can build your own.

## Index

- [The picture](#the-picture)
- [Start it](#start-it)
- [Stop 1 putting the app together](#stop-1-putting-the-app-together)
- [Stop 2 preparing what the endpoint needs](#stop-2-preparing-what-the-endpoint-needs)
- [Stop 3 the endpoint](#stop-3-the-endpoint)
- [Stop 4 the service](#stop-4-the-service)
- [Stop 5 the repository](#stop-5-the-repository)
- [Stop 6 from exception to status code](#stop-6-from-exception-to-status-code)
- [Stop 7 more than one table](#stop-7-more-than-one-table)
- [Alive or ready](#alive-or-ready)
- [Which layer for which question](#which-layer-for-which-question)
- [An analogy](#an-analogy)
- [Real numbers](#real-numbers)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
sequenceDiagram
    participant C as Client
    participant A as api/v1/books.py
    participant S as services/books.py
    participant R as repositories/books.py
    participant P as PostgreSQL
    C->>A: POST /v1/books + key + JSON
    Note over A: key checked, session opened,<br/>JSON became BookCreate
    A->>S: create_book(session, data)
    S->>R: add(session, book)
    S->>P: commit: INSERT
    alt ISBN is new
        P-->>S: id and created_at
        S-->>A: Book
        A-->>C: 201 + Location + BookRead
    else ISBN exists
        P-->>S: UniqueViolation
        S-->>A: ConflictError
        A-->>C: 409 {"error": {"code": "isbn_exists"}}
    end
    Note over A: session closed
```

Text version: the api checks and translates, the service decides and commits, the repository talks to the database. Errors
travel back up and become a status code at the very end.

## Start it

```powershell
cd z_AI_FAST_API_Guide\example_bookshelf
uv sync                              # once: create .venv
Copy-Item .env.example .env          # once: then edit the secrets
uv run alembic upgrade head          # create the tables
uv run fastapi dev                   # http://127.0.0.1:8000/docs
```

On the `/docs` page, press **Authorize** and enter the `API_KEY` from your `.env`. Then create a book.

## Stop 1 putting the app together

```python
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
```

- `create_app()` is a function, so that every test can build a fresh app.
- The key is required in **one** place. A new router under `v1` is protected without anybody thinking of it.
- `max_body_size` refuses huge requests before they fill the memory.

## Stop 2 preparing what the endpoint needs

```python
"""Dependencies: things FastAPI prepares before it calls an endpoint."""

import secrets
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from bookshelf.config import Settings, get_settings

SettingsDep = Annotated[Settings, Depends(get_settings, scope="lifespan")]


def get_engine(settings: SettingsDep) -> Iterator[Engine]:
    """One engine, and so one connection pool, from startup to shutdown."""
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    yield engine
    engine.dispose()


EngineDep = Annotated[Engine, Depends(get_engine, scope="lifespan")]


def get_session(engine: EngineDep) -> Iterator[Session]:
    """One session per request. Leaving the with block rolls back what was not committed."""
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]

api_key_header = APIKeyHeader(name="X-API-Key")


def require_api_key(
    key: Annotated[str, Security(api_key_header)],
    settings: SettingsDep,
) -> None:
    expected = settings.api_key.get_secret_value()
    # compare_digest takes the same time wherever the first difference is.
    if not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "APIKey"},
        )
```

```text
settings (lifespan) ──► engine (lifespan) ──► session (request) ──► endpoint
      └──────────────► require_api_key (request)
```

- `get_engine` runs once. `pool_pre_ping=True` tests a connection before it is lent out, so a restart of the database does
  not lead to errors.
- `get_session` runs for every request. There is **no commit** in it.
- `SessionDep` is only a short name for a long type.

## Stop 3 the endpoint

```python
@router.post(
    "", response_model=BookRead, status_code=status.HTTP_201_CREATED, responses={**CONFLICT}
)
def create_book(
    data: BookCreate, session: SessionDep, request: Request, response: Response
) -> Book:
    book = books.create_book(session, data)
    response.headers["Location"] = str(request.url_for("get_book", book_id=book.id).path)
    return book
```

Three lines: call the service, set a header, return the result. Everything else is in the signature: which data comes in,
what goes out, which code means success.

The function returns a database object, and `response_model=BookRead` turns it into JSON. That works because `BookRead` has
`from_attributes=True`.

## Stop 4 the service

```python
def create_book(session: Session, data: BookCreate) -> Book:
    book = Book(**data.model_dump())
    books.add(session, book)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if isinstance(exc.orig, pg_errors.UniqueViolation):
            message = f"A book with ISBN {data.isbn} already exists"
            raise ConflictError("isbn_exists", message) from exc
        raise
    return book
```

This is the heart. Read it slowly:

1. `data.model_dump()` turns the checked input into a dictionary, and `Book(**...)` into a row that does not exist yet.
2. `commit()` sends the `INSERT`. **Only now** do we know whether the ISBN is free.
3. If the database says no, the service cleans up with `rollback()` and translates the error into the language of the
   library.
4. Any other error is raised again. Never turn an unknown problem into a "409 exists already".

### Why there is no check before

It would be natural to ask first: "Is there a book with this ISBN?" Then two requests can ask at the same moment, both hear
"no", and both insert. You have seen it in [03](03_CRUD_Examples.ipynb#why-memory-is-not-enough): ten out of ten. The
unique constraint cannot be fooled. Ten simultaneous requests to this service:

```text
[201, 409, 409, 409, 409, 409, 409, 409, 409, 409]
```

You may add a check for a nicer message. The constraint must still be there.

## Stop 5 the repository

```python
"""Queries on the book table."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bookshelf.db.models import Book


def get(session: Session, book_id: int) -> Book | None:
    return session.get(Book, book_id)


def get_for_update(session: Session, book_id: int) -> Book | None:
    """Like get, but other transactions must wait before they can lock or change this row."""
    return session.scalar(select(Book).where(Book.id == book_id).with_for_update())


def list_page(
    session: Session, *, author: str | None, limit: int, offset: int
) -> tuple[list[Book], int]:
    """Return one page of books, and how many books there are on all pages together."""
    query = select(Book)
    if author is not None:
        query = query.where(Book.author == author)

    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    # Without order_by, PostgreSQL may return rows in any order and pages could overlap.
    page = session.scalars(query.order_by(Book.id).limit(limit).offset(offset)).all()
    return list(page), total


def add(session: Session, book: Book) -> None:
    session.add(book)


def delete(session: Session, book: Book) -> None:
    session.delete(book)
```

Only questions, no decisions. `get` returns `None` when there is nothing. Whether that is a problem is decided by the
service. And nobody commits here, because the service may want to call two repositories in one transaction.

## Stop 6 from exception to status code

```python
STATUS_FOR_ERROR: dict[type[BookshelfError], int] = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
}
```

```text
NotFoundError      → 404 ┐
ConflictError      → 409 ├─► {"error": {"code": ..., "message": ..., "fields": ...}}
wrong input        → 422 │
wrong key          → 401 │
a bug              → 500 ┘   without details, those are in the log
```

One exception: a body that is too large gets a **413** as plain text. FastAPI answers it before these handlers are
reached.

## Stop 7 more than one table

Borrowing a book needs two tables and a decision in between. That is where a transaction and a lock are needed:

```python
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
```

```text
without the lock                          with FOR UPDATE

Ada:  count → 0 of 1 out                  Ada:  lock, count → 0 of 1, insert, commit
Alan: count → 0 of 1 out                  Alan:       waits ......................... count → 1 of 1 → 409
both insert → 2 loans, 1 copy
```

The fee is calculated in [domain/fees.py](example_bookshelf/src/bookshelf/domain/fees.py). That file imports neither
FastAPI nor SQLAlchemy. Its five tests need no database and take a few hundredths of a second together.

## Alive or ready

```python
@router.get("/health")
def health() -> dict[str, str]:
    """Liveness: the process answers. It deliberately does not touch the database."""
    return {"status": "ok"}


@router.get("/ready")
def ready(session: SessionDep) -> dict[str, str]:
    """Readiness: the process can do real work, which needs the database."""
    try:
        session.execute(text("SELECT 1"))
    except OperationalError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, detail="The database does not answer"
        ) from exc
    return {"status": "ready"}
```

| | `/health` | `/ready` |
|---|---|---|
| Question | Is the process alive? | Can it do its work? |
| Asks the database | no | yes |
| If it fails | restart the process | send no requests for a while |

If `/health` asked the database, a short database problem would make a monitor restart all your servers, which helps
nobody.

## Which layer for which question

| Question | Layer |
|---|---|
| Is `year` a number? | schema |
| Is the key right? | dependency |
| Does book 12 exist? | service, with the repository |
| May this person borrow another book? | service |
| How high is the fee? | domain |
| Is the ISBN unique? | database |
| Is this a 404 or a 409? | api/errors |

## An analogy

A hospital. Reception checks your card and your form (api). The doctor decides (service). The nurse fetches the file from
the archive (repository). The archive itself makes sure that no file number is given twice (database). A medical textbook
tells the doctor what a value means (domain), and it does not care who the patient is.

Where the analogy breaks: in a hospital, one person sometimes does two jobs in an emergency. In your code, please not.

## Real numbers

| What | Value |
|---|---|
| Median time for `GET /v1/books/{id}`, with key check and database | 3 to 8 ms |
| 500 list requests from 50 threads at once | 2 to 3 s, all 200 |
| Ten simultaneous requests for the last copy | one 201, nine 409 |

*(Laptop with 8 cores, everything on one computer, 2026-12-31.)*

## What can go wrong

| Mistake | Effect | Better |
|---|---|---|
| SQL in the endpoint | cannot be tested without HTTP, cannot be used by the worker | repository |
| `raise HTTPException` in the service | the service only works inside a web server | own exceptions, one handler |
| `commit()` in the repository | two calls = two transactions, and half of the work can be saved | commit in the service |
| `except Exception: raise ConflictError` | real bugs look like duplicates | check the kind of error |
| Returning the `Book` without `response_model` | new columns leak to the client | always set `response_model` |
| Parsing a file while a transaction is open | the connection is blocked for seconds | first calculate, then open the session |

## Try it

1. Set a breakpoint in each of the seven files ([16 · Debugging](16_Debugging_and_Troubleshooting.md)), send a
   `POST /v1/books`, and step through.
2. Send the same request twice and find the line where the 409 is born.
3. Remove `session.commit()` in `update_book` and run the tests. Which test notices? Put it back.
4. Add `GET /v1/loans/{loan_id}` yourself: repository, service, endpoint, one test for 200 and one for 404.
5. Close everything and draw [the picture](#the-picture) from memory.

## Recap

- api: HTTP. Service: decision and commit. Repository: queries. Domain: thinking. Database: guarantees.
- Try to insert, and handle the conflict. Do not ask first.
- Errors are born deep down and get their status code at the top.
- `/health` = alive, `/ready` = able to work.

**Explain it back:** Why does the repository return `None` for an unknown book instead of raising a 404?

Next: [10 · MF4 files](10_MF4_Files.ipynb)
