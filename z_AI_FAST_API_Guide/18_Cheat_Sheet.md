# 18 · Cheat sheet: commands, codes, words and answers

> For looking things up. The explanations are in the lessons.

## Index

- [Every day](#every-day)
- [Commands by tool](#commands-by-tool)
- [Status codes](#status-codes)
- [Small patterns](#small-patterns)
- [Words](#words)
- [Ten questions for gate F4](#ten-questions-for-gate-f4)
- [Answers to Explain it back](#answers-to-explain-it-back)
- [Official documentation](#official-documentation)

## Every day

```powershell
uv sync                                  # packages as in uv.lock
uv run fastapi dev                       # start the server, http://127.0.0.1:8000/docs
uv run pytest -x --lf                    # tests: only the failed ones, stop at the first
uv run ruff check . --fix                # find mistakes and repair the simple ones
uv run ruff format .                     # format
git add -p                               # look at every change before you commit it
git commit -m "Add file upload endpoint"
```

## Commands by tool

### uv

| Command | Does |
|---|---|
| `uv add NAME` · `uv add --dev NAME` | add a package for the program · for development |
| `uv remove NAME` | remove it |
| `uv sync` · `uv sync --locked` | install · fail if the lock file is outdated |
| `uv run CMD` | run something in the project environment |
| `uv run python -m PACKAGE.MODULE` | run one of your modules |
| `uv lock --upgrade-package NAME` | newer version of one package |
| `uv tree` | who needs which package? |

### FastAPI

| Command | Does |
|---|---|
| `fastapi dev [FILE]` | development: reload, only this computer |
| `fastapi run [FILE]` | production: no reload, all addresses |
| `--port 8001` · `--host 0.0.0.0` | another port · reachable from outside |
| `uvicorn pkg.main:app --reload` | the same, without the `fastapi` command |

### Alembic

| Command | Does |
|---|---|
| `alembic revision --autogenerate -m "..."` | draft from the models. **Read it!** |
| `alembic upgrade head` · `downgrade -1` | to the newest state · one step back |
| `alembic current` · `history` · `check` | where am I? · all steps · is something missing? |

### psql

| Command | Does |
|---|---|
| `psql -h 127.0.0.1 -U USER -d DB` | connect |
| `\l` · `\dt` · `\d TABLE` · `\du` | databases · tables · one table · roles |
| `\x` · `\timing` · `\q` | long rows · measure · quit |
| `EXPLAIN ANALYZE SELECT ...` | how was it found, and how long did it take? |

### pytest

| Command | Does |
|---|---|
| `-k "text"` · `-m "not db"` | by name · by marker |
| `-x` · `--lf` · `-v` · `-s` | stop · last failed · verbose · show prints |
| `--cov=PKG --cov-report=term-missing` | lines without a test |

### Docker

| Command | Does |
|---|---|
| `docker compose up -d` · `down` | start · stop, and keep the data |
| `docker compose down -v` | **and delete the data** |
| `docker compose logs -f NAME` · `exec NAME sh` | read the log · a command line inside |

### Bruno

| Command | Does |
|---|---|
| `bru run --env local` | the whole collection |
| `bru run FOLDER --tags=smoke --bail` | a part of it, stop at the first failure |
| `bru import openapi --source URL --output DIR` | make a collection from your API |

## Status codes

| | | |
|---|---|---|
| **200** read, changed | **201** created | **202** accepted, not done yet |
| **204** done, no content | **401** who are you? | **403** you may not |
| **404** does not exist | **405** wrong method | **409** clashes with existing data |
| **413** too large | **415** wrong file type | **422** data does not fit |
| **500** my bug | **503** not now | |

## Small patterns

```python
# a required value, and an optional one with limits
def endpoint(book_id: int, limit: Annotated[int, Query(ge=1, le=100)] = 20): ...

# a short name for a dependency
SessionDep = Annotated[Session, Depends(get_session)]

# one engine for the app
EngineDep = Annotated[Engine, Depends(get_engine, scope="lifespan")]

# only what was sent (PATCH)
changes = data.model_dump(exclude_unset=True)       # or fields with MISSING

# insert, and handle a duplicate
try:
    session.commit()
except IntegrityError as exc:
    session.rollback()
    raise ConflictError(...) from exc

# load relations together
select(Book).options(selectinload(Book.loans))

# the next job, without collisions
select(Job).where(Job.status == "queued").order_by(Job.created_at).limit(1).with_for_update(skip_locked=True)

# the current time, with a zone
datetime.now(UTC)

# replace a dependency in a test
app.dependency_overrides[get_session] = my_session
```

## Words

| Word | Meaning |
|---|---|
| **API** | a program that answers other programs |
| **ASGI** | the agreement between a Python web server and a web app |
| **CRUD** | create, read, update, delete |
| **Dependency** | something an endpoint needs and FastAPI provides |
| **Endpoint** | one method plus one path, and the function behind it |
| **Engine** | the way to the database, with a pool of connections |
| **Fixture** | something that a test gets prepared |
| **Idempotent** | doing it twice has the same effect as doing it once |
| **Lifespan** | the time from the start of the app to its end |
| **Middleware** | code around every request |
| **Migration** | one step in the history of the tables |
| **ORM** | classes for tables, objects for rows |
| **Payload** | the data in a message |
| **Pool** | open connections that are lent out |
| **Race condition** | the result depends on who is faster |
| **Repository** | the layer with the queries. Also: the folder that Git manages |
| **Schema** | the shape of data (Pydantic). In PostgreSQL: a folder for tables |
| **Service** | the layer with the use cases |
| **Session** | the objects you are working on, and their transaction |
| **Transaction** | all changes, or none |

## Ten questions for gate F4

Try each one aloud for two minutes, before you open the answer.

<details><summary>1. HTTP methods, idempotency and status codes</summary>

`GET` reads, `POST` creates, `PUT` replaces, `PATCH` changes a part, `DELETE` removes. All except `POST` (and sometimes
`PATCH`) are idempotent, so a client may repeat them. 2xx worked, 4xx mistake of the client, 5xx mistake of the server.
[03](03_HTTP_Methods_and_CRUD.md)

</details>
<details><summary>2. REST resources and pagination</summary>

Paths are nouns, the method is the verb. Lists have a limit, an offset, a total and a fixed order. For very large tables,
keyset pagination is better, because `offset` has to count through all skipped rows.
[03](03_HTTP_Methods_and_CRUD.md#lists-filter-sort-page)

</details>
<details><summary>3. Pydantic validation</summary>

A model converts what fits and refuses the rest, with the place and the reason. Separate models for create, update and
read. The read model is a filter against leaks. [02](02_Pydantic_Explained.ipynb)

</details>
<details><summary>4. Dependency injection</summary>

The endpoint says what it needs, FastAPI provides it. Shared within one request, can depend on others, can clean up with
`yield`, and can be replaced in tests. [01](01_FastAPI_Lessons.md#dependencies)

</details>
<details><summary>5. Session and transaction</summary>

One engine per app, one session per request, one commit per use case. `flush` sends SQL, `commit` makes it final and
visible. Without `commit`, everything is rolled back when the session closes. [07](07_SQLAlchemy_Explained.md)

</details>
<details><summary>6. Indexes and N+1</summary>

An index is a sorted list with pointers: faster reading, slower writing. N+1: one query for a list, and one more for each
element. `selectinload` turns it into two. Prove both with numbers. [07](07_SQLAlchemy_Explained.md#the-n-plus-1-problem)

</details>
<details><summary>7. Background jobs, retries, idempotency</summary>

202 and a job that can be asked. A table as a queue, with `FOR UPDATE SKIP LOCKED`. A job can run twice, so the work must be
idempotent: delete the old results and insert the new ones in one transaction. [11](11_Uploads_and_Jobs.ipynb)

</details>
<details><summary>8. API keys, OAuth2, JWT</summary>

Key: for programs, simple, can be changed at once. JWT: signed, not encrypted, checked without a database, but cannot be
called back before it expires. OAuth2 describes how to get a token. [12](12_Authentication_Explained.md)

</details>
<details><summary>9. Unit and integration tests</summary>

Unit: one function, no database, milliseconds. Integration: with a real PostgreSQL, because constraints, `JSONB` and locks
behave differently elsewhere. Each test is rolled back. [13](13_Testing_with_pytest.md)

</details>
<details><summary>10. Docker</summary>

Image: a frozen package. Container: a running copy. Volume: storage that stays. Compose: starts several together, and they
reach each other by service name. [15](15_Docker_and_CI.md)

</details>

## Answers to Explain it back

First your own answer, aloud. Then compare.

<details><summary>00 · What happens at @app.get, and what happens later?</summary>

When the file is loaded, the decorator writes the function into the table of routes, once. Later, for every request, FastAPI
looks into that table and calls the function.

</details>
<details><summary>01 · limit=500, but only 100 is allowed</summary>

Server, middleware, router, dependencies, validation. There it stops with 422, and your function is never called. With a wrong
key, it would already stop at the dependencies, with 401.

</details>
<details><summary>01 examples · Why does list_films need no code for the key?</summary>

The router has `dependencies=[Depends(require_key)]`. That applies to all endpoints below it.

</details>
<details><summary>02 · {"title": null} in a PATCH</summary>

With `str | None = None`, it is accepted and arrives at the database as NULL. With `str | MISSING`, it is a 422, and only
leaving it out is allowed.

</details>
<details><summary>03 · DELETE twice: 204, then 404</summary>

Idempotent refers to the effect on the server: after one or two calls, the book is gone. The answer may differ.

</details>
<details><summary>03 examples · Ten times 201 in the race</summary>

All ten checked before the first one had saved. Between "check" and "save", the world can change.

</details>
<details><summary>04 · Why does a rule get numbers and not a file name?</summary>

It can be tested with five numbers, it works for every source, and it does not have to change when the file format changes.

</details>
<details><summary>05 · Why refuse to start?</summary>

You see the mistake at once, with the name of the setting. With an empty password, the error would appear later, somewhere
else, and with a misleading message.

</details>
<details><summary>06 · From a clone to an empty, correct database</summary>

Copy `.env.example` to `.env`, `docker compose up -d` (or create role and database), `uv sync`,
`uv run alembic upgrade head`.

</details>
<details><summary>07 · Why share the engine, but not the session?</summary>

The engine only lends out connections, and is made for many threads. A session has open changes and one transaction. Two
requests would mix their work, and one `rollback` would throw away both.

</details>
<details><summary>07 examples · It has an id, but others cannot see it</summary>

`flush` sent the `INSERT`, but the transaction is still open. Others only see it after `commit`.

</details>
<details><summary>08 · Renaming with autogenerate</summary>

It drops the old column with all its data and creates an empty new one. Write `op.alter_column(..., new_column_name=...)`.

</details>
<details><summary>09 · Why does the repository return None?</summary>

It only knows whether there is a row. What a missing row means is decided by the service, and which status code it becomes is
decided by the api layer.

</details>
<details><summary>10 · Real recording or generated file?</summary>

Nobody knows for certain which faults a real recording contains. With a generated one, you built them in yourself, so the
test can compare exactly.

</details>
<details><summary>11 · FOR UPDATE, with and without SKIP LOCKED</summary>

`FOR UPDATE` waits for the locked row. `SKIP LOCKED` jumps over it and takes the next one. Workers in a queue should not wait
for each other.

</details>
<details><summary>12 · The salary in the JWT</summary>

Signed means that nobody can change it. Everybody who has the token can still read it. It does not belong there.

</details>
<details><summary>12 examples · Checking without a database</summary>

The signature proves that the server itself has written it. The price: the server cannot call it back before it expires.

</details>
<details><summary>13 · Green without commit</summary>

All requests in the test shared one session, so they saw changes that were never saved. A new session for every request, and
asking again with `GET`, made the tests honest.

</details>
<details><summary>14 · Requests that are supposed to fail</summary>

They document and check how the API behaves when something is wrong. That is part of its contract.

</details>
<details><summary>15 · Lock file first</summary>

Docker reuses unchanged steps. Packages change rarely, code changes often. So the slow step is only repeated when it has to
be.

</details>
<details><summary>16 · Three lines out of 90</summary>

The last one (what), the last one in your own code (where), then the statement or values that belong to it (with what).

</details>
<details><summary>17 · Not processed yet</summary>

Not an empty list with 200, because that means "checked, nothing found". Make the state visible: for example, a field with
the status of the last job in the answer, or a 409 that points to the job. What matters is that the client can tell the
difference, and that you can give a reason.

</details>

## Official documentation

| Topic | Address |
|---|---|
| FastAPI | <https://fastapi.tiangolo.com/tutorial/> |
| Pydantic | <https://docs.pydantic.dev/latest/> |
| SQLAlchemy 2.1 | <https://docs.sqlalchemy.org/en/21/> |
| Alembic | <https://alembic.sqlalchemy.org/en/latest/> |
| PostgreSQL | <https://www.postgresql.org/docs/current/> |
| pytest | <https://docs.pytest.org/en/stable/> |
| uv | <https://docs.astral.sh/uv/> |
| asammdf | <https://asammdf.readthedocs.io/en/latest/> |
| Bruno | <https://docs.usebruno.com/> |

Back to [00 · Start here](00_Start_Here.md)
