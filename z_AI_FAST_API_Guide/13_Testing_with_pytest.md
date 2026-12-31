# 13 · Testing with pytest: prove that it works

> Prerequisites: [09 · FastAPI with PostgreSQL](09_FastAPI_with_PostgreSQL.md). The test database from
> [06](06_PostgreSQL_Setup.md).

**The question:** How do I know that my API works, today and after the next change?

**The short answer:** Write small functions that call your code and `assert` what must be true. pytest finds and runs
them. Test the thinking without a database, the queries with a real one, and every endpoint with at least one good and one
bad request.

## Index

- [The picture](#the-picture)
- [Your first test](#your-first-test)
- [Running tests](#running-tests)
- [The same test with many values](#the-same-test-with-many-values)
- [Fixtures](#fixtures)
- [Testing endpoints](#testing-endpoints)
- [Testing with a real database](#testing-with-a-real-database)
- [Diagnostics for the whole API](#diagnostics-for-the-whole-api)
- [Coverage](#coverage)
- [An analogy](#an-analogy)
- [Real numbers](#real-numbers)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart TD
    A["API tests: some<br/>HTTP in, status and JSON out"] --> B["Database tests: some<br/>queries and constraints"]
    B --> C["Unit tests: many<br/>pure functions, no database"]
```

```text
            ▲  slower, closer to the user
           ╱ ╲       api     the whole app through TestClient
          ╱───╲      db      repositories, constraints, migrations
         ╱─────╲     unit    fees, rules, parser: milliseconds
```

Text version: many fast tests for the pure code at the bottom, fewer for the database, and the endpoints at the top.

## Your first test

```python
# tests/unit/test_fees.py
from datetime import date
from decimal import Decimal

from bookshelf.domain.fees import late_fee


def test_one_day_late_costs_fifty_cents():
    fee = late_fee(due_on=date(2027, 1, 15), returned_on=date(2027, 1, 16))

    assert fee == Decimal("0.50")
```

```powershell
uv run pytest
```

pytest finds tests by their **names**: files that start with `test_`, functions that start with `test_`. A test without
the prefix is never run, and nobody tells you.

Most tests have three parts, often separated by an empty line: **arrange** (prepare), **act** (call), **assert** (check).

`assert` is ordinary Python. pytest makes it talk. This is what you see when the maximum is missing in `late_fee`:

```text
....F                                                                                        [100%]
============================================ FAILURES =============================================
___________________________________ test_late_fee[a year late] ____________________________________

returned_on = datetime.date(2028, 1, 15), expected = '10.00'

    @pytest.mark.parametrize(
        ("returned_on", "expected"),
        [
            pytest.param(date(2027, 1, 10), "0.00", id="early"),
            pytest.param(date(2027, 1, 15), "0.00", id="on the due date"),
            pytest.param(date(2027, 1, 16), "0.50", id="one day late"),
            pytest.param(date(2027, 2, 4), "10.00", id="exactly at the maximum"),
            pytest.param(date(2028, 1, 15), "10.00", id="a year late"),
        ],
    )
    def test_late_fee(returned_on: date, expected: str) -> None:
>       assert late_fee(DUE, returned_on) == Decimal(expected)
E       AssertionError: assert Decimal('182.50') == Decimal('10.00')
E        +  where Decimal('182.50') = late_fee(datetime.date(2027, 1, 15), datetime.date(2028, 1, 15))
E        +  and   Decimal('10.00') = Decimal('10.00')

tests\unit\test_fees.py:24: AssertionError
===================================== short test summary info =====================================
FAILED tests/unit/test_fees.py::test_late_fee[a year late] - AssertionError: assert Decimal('182....
1 failed, 4 passed in 0.25s
```

Read it from the bottom: *which* test, then the lines with `E`: expected 10.00, got 182.50. Then the line with `>`: where.

## Running tests

| Command | Runs |
|---|---|
| `uv run pytest` | everything |
| `uv run pytest tests/unit` | one folder |
| `uv run pytest tests/api/test_books.py::test_delete_returns_204_then_404` | one test |
| `uv run pytest -k "patch or late_fee"` | tests whose name contains this. `-k` = keyword |
| `uv run pytest -m "not db"` | tests without the marker `db`. `-m` = marker |

| Flag | Meaning |
|---|---|
| `-v` | verbose: one line per test |
| `-q` | quiet: only the result |
| `-x` | stop at the first failure |
| `--lf` | last failed: only those that failed before. Practical while you repair |
| `--ff` | failed first, then the rest |
| `-s` | show `print()` output. Normally pytest only shows it for failed tests |
| `--tb=short` | shorter tracebacks. Also `line` and `no` |
| `--durations=5` | the five slowest tests |
| `--cov=bookshelf --cov-report=term-missing` | which lines were never run |

Flags that you always want belong into `pyproject.toml`:

```toml
[tool.pytest]
testpaths = ["tests"]
addopts = ["-ra", "--strict-markers"]
markers = ["db: needs a running PostgreSQL"]
```

`-ra` lists skipped and failed tests at the end. `[tool.pytest]` exists since pytest 9. Older projects use
`[tool.pytest.ini_options]`.

## The same test with many values

Five cases, one function. If one fails, you see which:

```python
@pytest.mark.parametrize(
    ("returned_on", "expected"),
    [
        pytest.param(date(2027, 1, 10), "0.00", id="early"),
        pytest.param(date(2027, 1, 15), "0.00", id="on the due date"),
        pytest.param(date(2027, 1, 16), "0.50", id="one day late"),
        pytest.param(date(2027, 2, 4), "10.00", id="exactly at the maximum"),
        pytest.param(date(2028, 1, 15), "10.00", id="a year late"),
    ],
)
def test_late_fee(returned_on: date, expected: str) -> None:
    assert late_fee(DUE, returned_on) == Decimal(expected)
```

```text
======================================= test session starts =======================================
platform win32 -- Python 3.12.13, pytest-9.2.0, pluggy-1.7.0 -- .venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: .
configfile: pyproject.toml
collecting ... collected 5 items

tests/unit/test_fees.py::test_late_fee[early] PASSED                                         [ 20%]
tests/unit/test_fees.py::test_late_fee[on the due date] PASSED                               [ 40%]
tests/unit/test_fees.py::test_late_fee[one day late] PASSED                                  [ 60%]
tests/unit/test_fees.py::test_late_fee[exactly at the maximum] PASSED                        [ 80%]
tests/unit/test_fees.py::test_late_fee[a year late] PASSED                                   [100%]

======================================== 5 passed in 0.02s ========================================
```

Look at the choice of values: early, **exactly** on the day, one day late, **exactly** at the maximum, far beyond. Mistakes
live at the borders: `<` instead of `<=`, one too many, one too few.

Two more tools for everyday life:

```python
with pytest.raises(ConflictError, match="already exists"):     # this must fail, and with this message
    create_book(session, data)

assert mean == pytest.approx(0.3)     # 0.1 + 0.2 is not exactly 0.3 for a computer
```

You need `approx` for every calculated decimal number, so for all statistics of measured values.

## Fixtures

A **fixture** prepares something that tests need. A test asks for it by **naming it as a parameter**. That is the same
idea as `Depends`.

```python
@pytest.fixture
def dune(client):                      # a fixture can use other fixtures
    response = client.post("/v1/books", json={...})
    return response.json()


def test_get_book(client, dune):       # pytest sees the names and builds both
    assert client.get(f"/v1/books/{dune['id']}").status_code == 200
```

- With `yield` instead of `return`, the part after it cleans up. You know this from
  [00](00_The_Basics.ipynb#9-open-and-close-with-yield).
- Normally a fixture runs again for **every test**. `scope="session"` runs it once for the whole run. Use that for
  expensive things that no test changes, such as the engine.
- Fixtures in `tests/conftest.py` are available everywhere. You do not import them.
- pytest brings some along: `tmp_path` (an empty folder for this test, perfect for generated MF4 files), `monkeypatch`
  (change something and undo it afterwards), `caplog` (look at log messages).

## Testing endpoints

`TestClient` sends requests to the app, without a server:

```python
def test_create_twice_returns_409(client: TestClient, dune: dict) -> None:
    response = client.post("/v1/books", json={**NEW_BOOK, "isbn": dune["isbn"]})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "isbn_exists"
    # The failed insert must not have broken the session: the API still works.
    assert client.get("/v1/books").json()["total"] == 1
```

**What to test for every endpoint.** Use this as a checklist:

| | Case | Example |
|---|---|---|
| ✅ | it works | 201, and the content is right |
| 🔍 | it really happened | ask again with `GET` |
| ❓ | the thing does not exist | 404 |
| 🧱 | bad data | 422, and the right field is named |
| 💥 | conflict | 409 |
| 🔑 | no key | 401 (see [diagnostics](#diagnostics-for-the-whole-api)) |
| 📏 | the borders of a list | `limit` 0 and 101, the last page, an empty page |

Your plan asks for one success and one failure per endpoint. That is the minimum.

### Replacing parts of the app

Tests must not use the real settings or the real database. FastAPI lets you replace any dependency:

```python
def client(settings: Settings, connection: Connection) -> Iterator[TestClient]:
    """The real app with test settings, on the connection that is rolled back afterwards."""

    def session_for_one_request() -> Iterator[Session]:
        # A new session per request, as in production. Sharing one would hide a missing commit.
        with open_session(connection) as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_session] = session_for_one_request
    with TestClient(app, headers={"X-API-Key": API_KEY}) as client:
        yield client
```

`app.dependency_overrides[original] = replacement`. The app itself is not changed. This is the reward for using
dependencies instead of global variables.

`with TestClient(app)` starts and stops the lifespan. Without `with`, dependencies with `scope="lifespan"` do not exist,
and you get a `DependencyScopeError`.

## Testing with a real database

**Which database?** A second PostgreSQL database that only exists for tests. Not SQLite: it has no `JSONB`, no
`SKIP LOCKED` and other rules. A test that is green on SQLite proves nothing about PostgreSQL.

Every test should start with empty tables. Deleting everything after each test is slow. Better: run each test in a
transaction, and **never commit it**.

```python
def connection(engine: Engine) -> Iterator[Connection]:
    """One outer transaction per test. It is always rolled back, so every test starts empty."""
    with engine.connect() as connection:
        outer = connection.begin()
        yield connection
        outer.rollback()


def open_session(connection: Connection) -> Session:
    """With create_savepoint, commit() only ends a savepoint inside the outer transaction."""
    return Session(connection, join_transaction_mode="create_savepoint")
```

```text
BEGIN                                    ← the fixture opens the outer transaction
   SAVEPOINT   request 1   RELEASE       ← the code believes that it commits
   SAVEPOINT   request 2   RELEASE
   asserts
ROLLBACK                                 ← the fixture throws everything away
```

The code under test calls `commit()` as usual. With `create_savepoint`, that only ends a savepoint inside the outer
transaction. At the end, everything disappears.

**A safety belt.** One forgotten setting, and your tests run against the wrong database. So the example refuses to start:

```python
assert settings.db_name.endswith("_test"), "tests must never touch a real database"
```

The tables are created by the **migrations**, not by `create_all`. That way, every test run also tests your migrations.

### How a test can lie

This happened while the example project was being written. In the first version, all requests of one test shared **one**
session:

```python
app.dependency_overrides[get_session] = lambda: session       # the same session for every request
```

You find this in many tutorials. All tests were green. Then `session.commit()` was removed from `update_book`, as an
experiment. **All tests were still green.** The second request looked into the same session, and saw the change that was
never saved. In production, every `PATCH` would have answered 200 and stored nothing.

The repair: every request gets its **own** session, as in real life, and the test asks again with `GET`. Now the missing
commit is found:

```text
F                                                                                            [100%]
============================================ FAILURES =============================================
______________________________ test_patch_changes_only_what_was_sent ______________________________
tests\api\test_books.py:81: in test_patch_changes_only_what_was_sent
    assert client.get(url).json() == response.json()  # a new session sees it: it was committed
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert {'id': 393, '...Herbert', ...} == {'id': 393, '...Herbert', ...}
E     
E     Omitting 7 identical items, use -vv to show
E     Differing items:
E     {'copies': 1} != {'copies': 3}
E     Use -v to get more diff
===================================== short test summary info =====================================
FAILED tests/api/test_books.py::test_patch_changes_only_what_was_sent - AssertionError: assert {'...
1 failed, 54 deselected in 0.44s
```

**What to learn from this:** a green test only counts if you have seen it red. Break your code on purpose from time to
time, and watch whether a test notices.

## Diagnostics for the whole API

Some things must be true for **every** endpoint, including those that you write next month. So do not test them one by
one. Read the list of endpoints from the app itself:

```python
ENDPOINTS = [
    (method.upper(), path)
    for path, operations in create_app().openapi()["paths"].items()
    for method in operations
]
PROTECTED = [(method, path) for method, path in ENDPOINTS if path not in PUBLIC]
```

Then one test covers all of them:

```python
@pytest.mark.parametrize(("method", "path"), PROTECTED)
@pytest.mark.parametrize("key", [None, "wrong"])
def test_every_v1_endpoint_needs_the_key(
    client: TestClient, method: str, path: str, key: str | None
) -> None:
    del client.headers["X-API-Key"]
    headers = {} if key is None else {"X-API-Key": key}
    assert client.request(method, with_numbers(path), headers=headers).status_code == 401
```

If somebody adds a router and forgets the key, this test fails without anybody having to think of it. The file
[test_diagnostics.py](example_bookshelf/tests/api/test_diagnostics.py) checks more:

| Test | Question |
|---|---|
| `test_public_endpoints_work_without_a_key` | do `/health` and `/ready` answer? |
| `test_every_v1_endpoint_needs_the_key` | 401 without a key, and with a wrong one? |
| `test_no_endpoint_crashes_on_an_empty_request` | nowhere a 500? |
| `test_without_a_database_it_is_alive_but_not_ready` | 200 for `/health`, 503 for `/ready`? |
| `test_a_bug_becomes_a_500_that_hides_the_details` | no secrets in error messages? |
| `test_there_are_endpoints_to_check` | is the list not empty? Otherwise, all of the above would pass by doing nothing |

> Older examples loop over `app.routes`. Since FastAPI 0.137, included routers are no longer unpacked there, so such a
> loop finds almost nothing, and the test is green for the wrong reason. `app.openapi()["paths"]` is reliable.

## Coverage

```powershell
uv run pytest --cov=bookshelf --cov-report=term-missing
```

The last column shows line numbers that no test has reached. An extract for the example project:

```text
Name                                     Stmts   Miss  Cover   Missing
src\bookshelf\config.py                     16      1    94%   32
src\bookshelf\services\books.py             41      2    95%   30, 52
src\bookshelf\services\loans.py             30      1    97%   20
TOTAL                                      363      4    99%
```

Use it to **find** what you forgot. Do not use it as a goal. Coverage only says that a line was run, not that the result
was checked. In the story above, coverage was 99% before and after, and the bug was invisible.

## An analogy

Tests are like the smoke detectors in a house. They are boring as long as nothing happens. A detector without a battery
looks exactly like a good one. That is why there is a test button: hold a match under it now and then.

Where the analogy breaks: a smoke detector finds any smoke. A test finds only what you asked it.

## Real numbers

| What | Value |
|---|---|
| All 55 tests of the example, with PostgreSQL | 3.8 s, of which 2 s are one test that waits for a missing database |
| The 5 unit tests | 0.02 s |
| Mistakes built in on purpose, at the end | 15, and all were found |

*(Laptop with 8 cores, pytest 9.2, PostgreSQL 18.2 on the same computer, 2026-12-31.)*

## What can go wrong

| You see | Reason | Fix |
|---|---|---|
| `collected 0 items` | wrong names, or wrong folder | `test_*.py`, `def test_...`, `testpaths` |
| `ModuleNotFoundError` | the package is not installed | `uv sync`, `[build-system]` in `pyproject.toml` |
| `fixture 'client' not found` | a typo, or `conftest.py` is in the wrong folder | `uv run pytest --fixtures` lists all of them |
| `'dbb' not found in 'markers' configuration option` | a typo in a marker | correct it, or register it in `pyproject.toml` |
| `import file mismatch` | two test files with the same name | `__init__.py` in the test folders |
| Green alone, red together | tests share data | each test creates what it needs |
| Red alone, green together | a test needs the leftovers of another one | the same |
| A test fails once a week | random numbers without a seed, or the current time | fixed seed, fixed date |
| Warning about `httpx` and `TestClient` | an old package | `uv add --dev httpx2` |

## Try it

In `example_bookshelf`:

1. `uv run pytest`, then `uv run pytest -m "not db"`. Compare the times.
2. Change `<=` or a number in [fees.py](example_bookshelf/src/bookshelf/domain/fees.py) and watch what happens. Undo it.
3. The coverage report says that line 20 in `services/loans.py` was never run. Open it. Which case is missing? Write the
   test. *(Somebody wants to borrow a book that does not exist.)*
4. Remove `dependencies=[Depends(require_api_key)]` in `main.py`. How many tests fail? Undo it.

## Recap

- Names decide: `test_*.py` and `test_*()`.
- Pure code: many fast tests. Database: a real PostgreSQL, rolled back after every test.
- Every endpoint: one good request, one bad one, and look whether it was really saved.
- What must be true everywhere, test everywhere, with the list from `app.openapi()`.
- Trust a test only after you have seen it fail.

**Explain it back:** Why did the tests stay green without `commit()`, and what made them honest?

Next: [14 · Bruno](14_Bruno_API_Client.md)
