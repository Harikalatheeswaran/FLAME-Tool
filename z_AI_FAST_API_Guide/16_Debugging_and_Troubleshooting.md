# 16 · Debugging and troubleshooting: something is wrong, where do I look

> Prerequisites: none. Come back here whenever you are stuck.

**The question:** Something does not work. How do I find the reason without guessing?

**The short answer:** Read the last line of the error first, then the last line that is **your** file. Find out which layer
answers: network, FastAPI, your code or the database. Change one thing at a time.

## Index

- [The picture](#the-picture)
- [Reading a traceback](#reading-a-traceback)
- [The debugger in VS Code](#the-debugger-in-vs-code)
- [Logging instead of print](#logging-instead-of-print)
- [See the SQL](#see-the-sql)
- [PowerShell traps](#powershell-traps)
- [The big table](#the-big-table)
- [When you are really stuck](#when-you-are-really-stuck)
- [An analogy](#an-analogy)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart TD
    S["It does not work"] --> A{"Do you get any HTTP answer?"}
    A -->|"no, connection refused"| N["server is not running, or wrong port"]
    A -->|"yes"| B{"Which code?"}
    B -->|"401"| K["key or header"]
    B -->|"404 or 405"| R["path or method: compare with /docs"]
    B -->|"422"| V["read loc in the answer"]
    B -->|"500"| L["read the traceback in the terminal"]
    L --> D{"Which name is in the last line?"}
    D -->|"psycopg, sqlalchemy"| DB["database"]
    D -->|"pydantic, fastapi"| F["model or response model"]
    D -->|"your package"| Y["your code"]
```

Text version: no answer = server or port. 4xx = the request, and the answer says why. 5xx = your side, and the terminal says
why.

## Reading a traceback

A traceback is long because it lists every function that was active. You need three lines of it:

```text
Traceback (most recent call last):
  File "...\uvicorn\protocols\http\httptools_impl.py", line 437, in run_asgi
  ... 60 lines from libraries: skip them ...
  File ".\src\bookshelf\api\v1\books.py", line 40, in create_book
    book = books.create_book(session, data)
  File ".\src\bookshelf\services\books.py", line 24, in create_book      ◄ 2. the last line in YOUR code
    session.commit()
  ... 30 lines from SQLAlchemy ...
sqlalchemy.exc.DataError: (psycopg.DataError) PostgreSQL text fields     ◄ 1. start here: what happened
cannot contain NUL (0x00) bytes
[SQL: INSERT INTO book (isbn, title, ...) VALUES (...)]                  ◄ 3. with which data
[parameters: {'isbn': '2203070434900', 'title': 'a\x00b', ...}]
```

1. **The last line** says what happened.
2. **The last line that is your own file** says where.
3. Below it, SQLAlchemy shows the statement and the values.

This is a real bug that was found in the example project: a title with an invisible character caused a 500. The repair was a
check in the [schema](example_bookshelf/src/bookshelf/schemas/common.py), and a test, so that it cannot come back.

`The above exception was the direct cause of the following exception` means `raise ... from ...`. The original reason is in
the upper part.

## The debugger in VS Code

`print` shows what you thought of. A debugger shows everything. You stop the program at a line and look around.

Create `.vscode/launch.json` in the top folder of your repository:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Bookshelf API",
      "type": "debugpy",
      "request": "launch",
      "module": "uvicorn",
      "args": ["bookshelf.main:app", "--port", "8000"],
      "cwd": "${workspaceFolder}/z_AI_FAST_API_Guide/example_bookshelf",
      "python": "${workspaceFolder}/z_AI_FAST_API_Guide/example_bookshelf/.venv/Scripts/python.exe",
      "justMyCode": true
    }
  ]
}
```

| Entry | Meaning |
|---|---|
| `type: debugpy` | the Python debugger. In old files you will find `python` |
| `module: uvicorn` | like `python -m uvicorn` |
| `args` | what comes after it. No `--reload`: it restarts the program while you are looking at it |
| `cwd` | the folder in which it starts, so that `.env` is found |
| `python` | which Python: the one with your packages |
| `justMyCode` | do not step into libraries |

For your own project, change the package name and remove the folders of this guide from both paths.

1. Click to the left of a line number. A red dot appears: a **breakpoint**.
2. Press **F5**, and send a request with Bruno or `/docs`.
3. The program stops at the dot. On the left, you see all variables.

| Key | Does |
|---|---|
| F10 | run this line, and stop at the next one |
| F11 | go into the function |
| Shift+F11 | finish this function |
| F5 | go on until the next breakpoint |

In the **Debug Console**, you can type any expression, for example `data.model_dump()` or `session.new`.

*(Tested with the debugger extension 2026.6: it starts, it stops at the breakpoints, and both expressions work. The
keys were not pressed by hand.)*

**Tests are even easier:** click the beaker icon on the left, right-click a test, *Debug Test*. No server, no request, and
you can repeat it as often as you like.

## Logging instead of print

`print` has no time, no level and no name, and you have to delete it again. The standard library has something better:

```python
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(name)s: %(message)s")   # once, at the start
log = logging.getLogger(__name__)                                                                     # in every module

log.info("book %s lent to reader %s", book.id, reader_id)
try:
    ...
except ZeroDivisionError:
    log.exception("fee could not be calculated")      # adds the traceback by itself
```

```text
2026-12-31 21:18:33,743 INFO    bookshelf.services.loans: book 12 lent to reader 7
2026-12-31 21:18:33,743 ERROR   bookshelf.services.loans: fee could not be calculated
Traceback (most recent call last):
```

| Level | Use it for |
|---|---|
| `DEBUG` | details that only help while searching |
| `INFO` | normal events: job started, job finished |
| `WARNING` | strange, but it goes on |
| `ERROR` | something failed |

- Never log passwords, keys or whole files.
- **Structured logs** (P7) write one JSON object per line instead of a sentence. Then a program can filter: "all lines of
  job 42".

## See the SQL

If you wonder what SQLAlchemy is doing, let it tell you, for a moment:

```python
engine = create_engine(url, echo=True)
```

Every statement appears in the terminal. Lesson [07](07_SQLAlchemy_Examples.ipynb) does the same more neatly.

## PowerShell traps

**`curl` with JSON.** Windows PowerShell 5.1 damages quotation marks inside arguments. You send correct JSON, and the
server receives broken JSON. Use this instead:

```powershell
$headers = @{ "X-API-Key" = "change-me-too" }
$body = @{ isbn = "9780000099999"; title = "Emma"; author = "Jane Austen"; year = 1815 } | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/books -Headers $headers -ContentType "application/json" -Body $body
```

`@{ ... }` is a dictionary, `ConvertTo-Json` makes JSON from it. Or put the JSON into a file and use
`curl.exe -d "@body.json"`. Write `curl.exe` with the ending: in PowerShell 5.1, `curl` alone is a different command.

**Writing files.** `>` and `Out-File` save as UTF-16 in version 5.1, and Python cannot read that as UTF-8. `Set-Content
-Encoding UTF8` puts an invisible mark at the beginning, and `pyproject.toml` becomes unreadable:
`TOMLDecodeError: Invalid statement (at line 1, column 1)`. Create text files in VS Code.

**Port in use.** Who is it?

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object OwningProcess
Get-Process -Id 10132          # the number from the line above
Stop-Process -Id 10132         # only if it is really your old server
```

**Scripts are forbidden.** `.venv\Scripts\Activate.ps1 cannot be loaded because running scripts is disabled`. You do not need
to activate anything: `uv run ...` works without it.

## The big table

| You see | Layer | Reason | More |
|---|---|---|---|
| `ModuleNotFoundError: No module named 'flame_tool'` | Python | package not installed, or started by path | [04](04_Project_Structure.md#what-can-go-wrong) |
| `ModuleNotFoundError: No module named 'zstd'`, or another package that you never heard of | Python | the installation was interrupted. A normal `uv sync` does not notice | `uv sync --reinstall` |
| `ImportError: cannot import name ... partially initialized module` | Python | circular import | [04](04_Project_Structure.md#who-may-import-whom) |
| `ValidationError ... Settings ... Field required` | settings | `.env` is missing, or wrong folder | [05](05_Settings_and_Secrets.md#what-can-go-wrong) |
| `Connection refused` on 5432 | database | PostgreSQL is not running | [06](06_PostgreSQL_Setup.md#what-can-go-wrong) |
| `password authentication failed` | database | password or role | [06](06_PostgreSQL_Setup.md#what-can-go-wrong) |
| `relation "book" does not exist` | database | migrations were not run | `alembic upgrade head` |
| `column ... does not exist` | database | model changed, migration missing | [08](08_Alembic_Migrations.md#the-daily-routine) |
| `IntegrityError` | database | a constraint said no | read `diag.constraint_name` |
| `PendingRollbackError` | session | an earlier error without `rollback` | [07](07_SQLAlchemy_Explained.md#what-can-go-wrong) |
| `DetachedInstanceError` | session | relation used after the session was closed | [07](07_SQLAlchemy_Explained.md#what-can-go-wrong) |
| Saved, but not there | session | `commit()` is missing | [07](07_SQLAlchemy_Explained.md#transactions) |
| 422, but the JSON is right | FastAPI | `Content-Type` is missing | [01](01_FastAPI_Lessons.md#what-can-go-wrong) |
| 500 with `ResponseValidationError` | FastAPI | your data does not fit the response model | the log names the field |
| A handler is ignored | FastAPI | it was added after the first request | add it in `create_app()` |
| Everything hangs while one request runs | FastAPI | blocking code inside `async def` | [01](01_FastAPI_Lessons.md#def-or-async-def) |
| `MdfException` or `ValueError: seek out of range` | asammdf | not an MF4 file, or cut off | [10](10_MF4_Files.ipynb#files-that-are-broken) |
| `PermissionError` when deleting a file | Windows | it is still open | `with MDF(path) as mdf:` |
| `Object of type int64 is not JSON serializable` | NumPy | NumPy number in a JSONB column | `int(x)`, `float(x)` |

## When you are really stuck

1. **Say it exactly.** "It does not work" → "`POST /v1/files` answers 500 when the file has an empty channel."
2. **Make it small.** Remove everything until only the mistake is left. Often you find it on the way.
3. **One change at a time.** With two changes, you never know which one helped.
4. **Question what you are sure of.** Is it really this file? This database? Print `__file__` and `engine.url`.
5. **Write a test that fails.** Then repair it. The test stays.
6. **After 30 minutes, ask.** Your AI rule allows explanations. Ask "why does this happen?" and not "write this for me".

For step 6, use the failure report from your templates:

```text
Component:     POST /v1/files
Conditions:    a file with one channel that has no samples
Failure:       500, ValueError: zero-size array to reduction operation minimum
Expected:      201, and the channel is stored with samples = 0
Repair scope:  only the summary function in mf4/parser.py
Recheck:       empty channel, normal channel, channel with NaN
```

## An analogy

A doctor does not give you ten pills at once. First the symptoms, then one test after the other, until only one
explanation is left.

Where the analogy breaks: you may ask a program to be ill again as often as you like. Use that.

## Try it

1. Start the example with F5, set a breakpoint in `services/books.py`, and create a book twice. Walk through the second
   attempt until you reach the `ConflictError`.
2. Stop PostgreSQL, or enter a wrong port in `.env`. Which messages do you get from `/health`, `/ready` and `/v1/books`?

## Recap

- Last line first, then the last line in your own code.
- 4xx: read the answer. 5xx: read the terminal.
- Breakpoints show more than `print`.
- Make it small, change one thing, write a test.

**Explain it back:** A traceback has 90 lines. Which three do you read, and in which order?

Next: [17 · From lessons to FLAME-Tool](17_From_Lessons_to_FLAME_Tool.md)
