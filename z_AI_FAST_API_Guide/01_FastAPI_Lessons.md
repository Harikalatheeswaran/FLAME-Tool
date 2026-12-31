# 01 · FastAPI lessons: from request to response

> Prerequisites: [00 · The basics](00_The_Basics.ipynb) (decorators, type hints, `yield`).
> Still want an honest F0 score? Take the diagnostic **before** you read on.

**The question:** What happens between a request arriving and JSON going back?

**The short answer:** You write ordinary functions. FastAPI reads their signature and does the work around them: it finds
the right function, prepares what it needs, converts and checks the input, and turns the result into JSON.

## Index

- [The picture](#the-picture)
- [What an API is](#what-an-api-is)
- [What FastAPI is made of](#what-fastapi-is-made-of)
- [The first app](#the-first-app)
- [Where each value comes from](#where-each-value-comes-from)
- [Checking values](#checking-values)
- [What goes back](#what-goes-back)
- [Errors](#errors)
- [Dependencies](#dependencies)
- [Routers](#routers)
- [Middleware](#middleware)
- [Start and stop](#start-and-stop)
- [def or async def](#def-or-async-def)
- [The documentation pages](#the-documentation-pages)
- [If you know an older version](#if-you-know-an-older-version)
- [An analogy](#an-analogy)
- [Real numbers](#real-numbers)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart TD
    C["Client: browser, Bruno, another program"] -->|"HTTP request"| U["Uvicorn: the server"]
    U --> M["Middleware: around every request"]
    M --> R{"Router: which function?"}
    R -->|"no such path"| E404["404"]
    R --> D["Dependencies: API key, session, settings"]
    D -->|"wrong key"| E401["401"]
    D --> V{"Validation: do the values fit?"}
    V -->|"no"| E422["422"]
    V --> F["Your function"]
    F --> O["Response model: filter and convert"]
    O -->|"HTTP response with JSON"| C
```

Text version: client → server → middleware → router → dependencies → validation → **your function** → response model →
client. If the path, the key or the values are wrong, your function is never called.

> **About the order.** Many overviews say "request → validation → dependency → handler → response", and so does the F0
> list. As a summary, that is fine. In detail, FastAPI runs the dependencies first and then checks the values of your
> function. So a request with a wrong key **and** wrong data gets a 401. Only a body that is not JSON at all is refused
> even earlier. The [notebook](01_FastAPI_Examples.ipynb#what-comes-first) shows it.

Every section below explains one box. To run the examples, open
[01 · FastAPI examples](01_FastAPI_Examples.ipynb) next to this page.

## What an API is

A website answers people with pages. An **API** (application programming interface) answers **programs** with data. The
program that asks is the **client**, the program that answers is the **server**. They talk in **HTTP**, which is plain
text with a fixed layout:

```text
REQUEST                                          RESPONSE

POST /v1/books HTTP/1.1      ◄ method, path      HTTP/1.1 201 Created          ◄ status code
Host: 127.0.0.1:8000         ┐                   content-type: application/json ┐ headers
Content-Type: application/json │ headers         location: /v1/books/12         ┘
X-API-Key: ...               ┘                                                 ◄ empty line
                             ◄ empty line        {"id": 12, "title": "Dune"}    ◄ body
{"title": "Dune", "year": 1965} ◄ body
```

| Part | Question it answers |
|---|---|
| Method (`GET`, `POST`, ...) | What do you want to do? |
| Path (`/v1/books/12`) | With which thing? |
| Query (`?author=Asimov&limit=5`) | How exactly: filter, sort, how many? |
| Headers | Extra information about the message: format, key |
| Body | The data itself, usually JSON |
| Status code (`201`) | How did it go? |

Which method and which code to use when is the subject of
[03 · HTTP methods and CRUD](03_HTTP_Methods_and_CRUD.md).

## What FastAPI is made of

FastAPI is a thin layer that makes two other libraries work together:

```text
┌──────────────────────────────────────────────┐
│  Your functions                              │
├──────────────────────────────────────────────┤
│  FastAPI    reads your signatures            │
├──────────────────────┬───────────────────────┤
│  Starlette           │  Pydantic             │
│  routes, requests,   │  converts and checks  │
│  middleware          │  data                 │
├──────────────────────┴───────────────────────┤
│  Uvicorn    the server: listens on a port    │
└──────────────────────────────────────────────┘
```

Uvicorn and Starlette understand each other because both follow **ASGI**, an agreement on how a Python web server talks
to a Python web app. When you read an error message, look at which of the four names is in it. That tells you where to
search.

## The first app

```python
# main.py
from fastapi import FastAPI

app = FastAPI()


@app.get("/hello/{name}")
def hello(name: str) -> dict[str, str]:
    return {"message": f"Hello {name}"}
```

```powershell
uv run fastapi dev main.py
```

```text
⚡️ Starting FastAPI in development mode

🐍 Using import string: main:app

🌐 Server started at http://127.0.0.1:8000
   Documentation at http://127.0.0.1:8000/docs

 Logs:

INFO:     Will watch for changes in these directories: ['C:\\Users\\you\\hello']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [11680] using WatchFiles
INFO:     Started server process [35312]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     127.0.0.1:52482 - "GET /hello/Ada HTTP/1.1" 200 OK
```

Open <http://127.0.0.1:8000/docs>. This page was made from your function: its path, its parameter, its types. Press
**Try it out** and send a request without any other tool.

**What the parts of the command mean**

| Part | Meaning |
|---|---|
| `uv run` | use the project's own Python and packages, without activating anything |
| `fastapi dev` | start the server for development: only reachable from this computer, restarts when you save |
| `main.py` | the file with `app`. Not needed when `[tool.fastapi] entrypoint = "bookshelf.main:app"` is in `pyproject.toml` |
| `--port 8001` | use another port when 8000 is taken |
| `--host 0.0.0.0` | accept connections from other computers. Needed inside a container, not on your laptop |
| `--no-reload` | do not restart on changes |
| `-e bookshelf.main:app` | name the app on the command line: module, colon, variable |
| `fastapi run` | the version for production: no restarts, listens on all addresses |

`fastapi dev` starts Uvicorn for you. In older projects you will see Uvicorn called directly. It is the same thing:

```powershell
uv run uvicorn main:app --reload --port 8000
```

`127.0.0.1` means "this computer". A **port** is a door number: many programs can listen on one computer, each behind its
own door. Stop the server with **Ctrl+C**.

## Where each value comes from

FastAPI decides from the signature where to look for a parameter:

```mermaid
flowchart TD
    A["A parameter of your function"] --> B{"Is its name in the path, like {book_id}?"}
    B -->|"yes"| P["path"]
    B -->|"no"| C{"Marked with Header, Query, Form or Depends?"}
    C -->|"yes"| X["what the mark says"]
    C -->|"no"| D{"Is its type a Pydantic model?"}
    D -->|"yes"| J["JSON body"]
    D -->|"no"| Q["query, after the question mark"]
```

```python
@app.patch("/books/{book_id}")
def change_book(
    book_id: int,                                   # path:   /books/12
    changes: BookUpdate,                            # body:   {"copies": 3}
    notify: bool = False,                           # query:  ?notify=true
    user_agent: Annotated[str | None, Header()] = None,   # header: User-Agent
): ...
```

- A parameter **without** a default value is required. **With** a default value it is optional.
- `Header()` turns `user_agent` into `User-Agent`, because Python names cannot contain a hyphen.
- Text from the URL is converted: `"12"` → `12`, `"true"` → `True`.
- The order of the parameters does not matter. Only names, types and marks do.

## Checking values

Put limits next to the type, inside `Annotated`:

```python
@app.get("/books")
def list_books(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,       # 1 to 100
    author: Annotated[str | None, Query(max_length=100)] = None,
): ...
```

`ge` = greater or equal, `gt` = greater than, `le` = less or equal, `lt` = less than. For text: `min_length`,
`max_length`, `pattern`. `Path(...)` and `Field(...)` take the same limits.

If a value does not fit, the client gets **422** and a list of everything that is wrong:

```json
{"detail": [
  {"type": "less_than_equal", "loc": ["query", "limit"],
   "msg": "Input should be less than or equal to 100", "input": "500", "ctx": {"le": 100}}
]}
```

| Key | Meaning |
|---|---|
| `loc` | where: `query`, `path`, `body` or `header`, then the name of the field |
| `msg` | what is wrong, for people |
| `type` | what is wrong, for programs |
| `input` | what was sent |

Read `loc` first. It answers most 422 questions. How models describe a whole body is the subject of
[02 · Pydantic explained](02_Pydantic_Explained.ipynb).

## What goes back

```python
@app.post("/books", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(data: BookCreate): ...
```

- **`response_model`** is a filter. Fields that are not in `BookRead` never leave the server, even if your function
  returns them. This protects you from publishing a password hash by accident.
- If you return exactly that type, a return type is enough: `def create_book(...) -> BookRead:`. Use `response_model`
  when you return something else that can be converted, for example a database object.
- **`status_code`** is the code for success. The default is 200.
- A function that returns `None` with `status_code=204` sends no body.
- To set a header, take a `Response` parameter: `response.headers["Location"] = "/books/12"`.

If your own data does not fit the response model, the client gets **500**, not 422. The mistake is yours, not theirs.

## Errors

`raise HTTPException` ends the request at once, from any depth:

```python
if book is None:
    raise HTTPException(status_code=404, detail="There is no book with id 12")
```

In a larger program the business code should not know about HTTP. It raises its own exceptions, and one **exception
handler** translates them in a single place:

```python
@app.exception_handler(NotFoundError)
def handle_not_found(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse({"error": {"code": exc.code, "message": exc.message}}, status_code=404)
```

```text
service:  raise NotFoundError("book_not_found", ...)      knows the library
handler:  NotFoundError → 404 + JSON                      knows HTTP
```

The example project does exactly this in [api/errors.py](example_bookshelf/src/bookshelf/api/errors.py), so every error
has the same shape. Clients love that: they need one piece of code for all errors.

## Dependencies

A **dependency** is something an endpoint needs and does not want to build itself: a database session, the settings, a
check of the API key. You write a function that provides it, and name it with `Depends`:

```python
def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]      # give it a short name once


@app.get("/books/{book_id}")
def get_book(book_id: int, session: SessionDep): ...       # and use it everywhere
```

Three reasons to like this:

1. Every endpoint gets the same thing in the same way.
2. A dependency can use other dependencies. FastAPI works out the order.
3. Tests can **replace** a dependency, without touching the endpoint. See
   [13 · Testing](13_Testing_with_pytest.md).

If two parts of one request need the same dependency, it runs **once** and the result is shared.

### How long a dependency lives

| `Depends(...)` | Opened | Closed | Use it for |
|---|---|---|---|
| `scope="lifespan"` | when the app starts | when the app stops | the engine with its connection pool, settings |
| default (`"request"`) | for each request | **after** the response was sent | a database session |
| `scope="function"` | for each request | after your function, **before** the response is sent | rare: cleanup that may still fail |

```text
app starts                                                                    app stops
   │ engine (lifespan) ───────────────────────────────────────────────────────── │
   │      request 1                         request 2                            │
   │      ├ session ┤                       ├ session ┤                          │
```

A lifespan dependency may only use other lifespan dependencies: something that lives long cannot depend on something that
is gone after one request.

### The commit trap

It is tempting to commit in the dependency, after `yield`. Do not. By then the client already has its answer:

```python
def get_session():
    with Session(engine) as session:
        yield session
        session.commit()        # too late: the response has been sent
```

What the client gets when that late commit fails (tried out with FastAPI 0.170.8):

| Where the failing code runs | The client sees |
|---|---|
| after `yield`, default scope | **200, "all good"**, although nothing was saved |
| after `yield`, `scope="function"` | 500 |

Commit inside the function that does the work. The example project does it in its
[services](example_bookshelf/src/bookshelf/services/books.py).

## Routers

One file with 40 endpoints is hard to read. An `APIRouter` collects the endpoints of one topic. The app then includes the
routers:

```python
# api/v1/books.py
router = APIRouter(prefix="/books", tags=["books"])


@router.get("/{book_id}")
def get_book(book_id: int): ...


# main.py
v1 = APIRouter(prefix="/v1", dependencies=[Depends(require_api_key)])
v1.include_router(books.router)
app.include_router(v1)          # GET /v1/books/{book_id}, protected by the key
```

- `prefix` is put in front of every path.
- `tags` groups the endpoints on the `/docs` page.
- `dependencies` applies to every endpoint below, also to those you add next month.

**Why `/v1`?** Other programs depend on the shape of your answers. If you must change it one day, `/v2` can exist next to
`/v1` until everybody has moved.

## Middleware

A middleware wraps **every** request, before the router and after your function:

```python
@app.middleware("http")
async def add_timing(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)          # everything else happens in here
    response.headers["X-Process-Time"] = f"{time.perf_counter() - start:.4f}"
    return response
```

```text
request ─►┌ middleware ─────────────────────────┐
          │  start the clock                    │
          │   ┌ router, checks, your function ┐ │
          │   └───────────────────────────────┘ │
          │  stop the clock, add a header       │
response◄─└─────────────────────────────────────┘
```

Use it for things that concern all requests: timing, a request number for the log, compression. For something that only
some endpoints need, use a dependency. It is easier to test, and it shows up in the documentation.

## Start and stop

Some things should happen once: open the connection pool at the start, close it at the end. That is a dependency with
`scope="lifespan"`:

```python
def get_engine(settings: SettingsDep) -> Iterator[Engine]:
    engine = create_engine(settings.database_url)
    yield engine            # the app runs
    engine.dispose()        # the app stops


EngineDep = Annotated[Engine, Depends(get_engine, scope="lifespan")]
```

You will meet two older forms in other projects:

| Form | Status |
|---|---|
| `@app.on_event("startup")` | deprecated, do not use it in new code |
| `FastAPI(lifespan=...)` with `@asynccontextmanager` | fine, still supported |
| `Depends(..., scope="lifespan")` | what the FastAPI documentation recommends today |

In tests, the lifespan only runs when you write `with TestClient(app) as client:`.

## def or async def

`async def` runs on the event loop, which all requests share. `def` runs in a separate thread. So a slow, blocking call
inside `async def` stops **everybody**. Ten requests at the same time, each of them waiting 0.3 seconds:

| Endpoint | Inside | All ten finished after |
|---|---|---:|
| `async def` | `time.sleep(0.3)` (blocks) | **3.01 s** |
| `def` | `time.sleep(0.3)` (blocks) | 0.31 s |
| `async def` | `await asyncio.sleep(0.3)` | 0.33 s |

```mermaid
flowchart TD
    A{"Is everything slow in this function called with await?"} -->|"yes"| B["async def"]
    A -->|"no, or not sure"| C["def"]
```

Ruff helps you a little: it reports `ASYNC251 Async functions should not call time.sleep`. It does not know every library
that blocks. SQLAlchemy with a normal `Session`, reading files, NumPy and asammdf all block. For them, use `def`. There are 40 threads
by default, so 40 blocking requests can run at the same time, and the next one waits for a free thread.

## The documentation pages

| Address | What it is |
|---|---|
| `/docs` | Swagger UI: read about the endpoints and try them |
| `/redoc` | the same information, nicer to read, not interactive |
| `/openapi.json` | the machine-readable description both pages are made from |

`openapi.json` follows a standard called **OpenAPI**. Bruno can import it
([14 · Bruno](14_Bruno_API_Client.md)), and tests can read the list of all endpoints from it.

`responses={404: {"model": ErrorResponse}}` on an endpoint adds your error answers to the documentation. FastAPI cannot
guess them.

## If you know an older version

Many projects still run a FastAPI from 2024 or 2025. These are the differences you will notice:

| Topic | Before | Now | Since |
|---|---|---|---|
| Missing API key or token | 403 | **401** | 0.122 |
| Code after `yield` | 0.106 to 0.117: before the response was sent | after the response was sent | 0.118 |
| JSON without `Content-Type: application/json` | accepted | 422 | 0.132 |
| List of all endpoints | loop over `app.routes` | read `app.openapi()["paths"]` | 0.137 |
| Upload limit | your own code | `max_body_size=` | 0.164 |
| Start and stop | `lifespan=` function | `Depends(..., scope="lifespan")` | 0.166 |
| `HEAD` requests | 405 | answered like `GET`, without a body | 0.170 |
| `TestClient` needs | `httpx` | `httpx2` (`httpx` still works, with a deprecation warning) | Starlette 1.x |

## An analogy

A library. The **doorman** (middleware) notes when you come and go. The **front desk** (router) finds out who can help
you. An **assistant** (dependency) looks at your card and unlocks the archive. The **clerk** (validation) checks that your
form is filled in correctly. The **librarian** (your function) does the real work. At the exit, somebody checks that you
only take what you may take (response model).

Where the analogy breaks: in a real library, one librarian serves one visitor at a time. Here, 40 requests can be served
side by side, so two of them can touch the same book in the same moment. That needs care, see
[09 · FastAPI with PostgreSQL](09_FastAPI_with_PostgreSQL.md).

## Real numbers

Measured on an 8-core laptop, Windows 11, Python 3.12.13, FastAPI 0.170.8, PostgreSQL 18.2, on 2026-12-31. Other
computers will differ.

| What | Value |
|---|---|
| One book from PostgreSQL through the example API, median of 200 requests | 3 to 8 ms |
| 500 list requests from 50 threads | 2 to 3 s, no error |
| Ten blocking requests, `async def` against `def` | 3.01 s against 0.31 s |

## What can go wrong

| Symptom | Cause | Fix |
|---|---|---|
| 422 with `model_attributes_type`, although the JSON looks right | no `Content-Type: application/json` header | send the header (Bruno and `json=` do it for you) |
| 422, `loc` is `["query", "data"]` | you expected a body, but the parameter has a simple type | use a Pydantic model, or `Body()` |
| 404 for `/books/latest`, or 422 because `latest` is not a number | `/books/{book_id}` was declared first and caught it | declare the fixed path before the one with `{}` |
| 405 Method Not Allowed | the path exists, but not with this method | look up the method in `/docs` |
| 307 Temporary Redirect instead of an answer | you called `/books/`, the path is `/books` (or the other way round) | use exactly the path from `/docs` |
| 500 with `ResponseValidationError` in the log | your data does not fit the response model | read the log: it names the field |
| `DependencyScopeError ... was not initialized` in a test | the lifespan did not run | `with TestClient(app) as client:` |
| `[Errno 10048] error while attempting to bind on address` | another server is already using this port | stop it, or use `--port 8001` |
| Your change has no effect | the server runs without reload, or you edited another copy | look for "Reloading..." in the terminal |

## Try it

1. Type the first app into an empty folder, without copying. Start it, and open `/docs`.
2. Call it with a wrong type and find the reason in `loc`.
3. Work through [01 · FastAPI examples](01_FastAPI_Examples.ipynb).
4. Close everything. Write an app with two endpoints from memory.

## Recap

- FastAPI reads the signature of your function: names, types, defaults, marks.
- Wrong input never reaches your function. The client gets 422, with `loc` telling where.
- `response_model` filters what goes out.
- Dependencies provide what a function needs. Commit before the function ends, not after `yield`.
- Write `def`, unless everything slow is awaited.

**Explain it back:** A client sends `limit=500` to an endpoint that allows 100. Which boxes of
[the picture](#the-picture) does the request pass, and where does it stop?

Next: [02 · Pydantic explained](02_Pydantic_Explained.ipynb)
