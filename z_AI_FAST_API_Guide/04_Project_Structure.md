# 04 · Project structure: where every file goes, and why

> Prerequisites: [01 · FastAPI lessons](01_FastAPI_Lessons.md). You can write an app in one file.

**The question:** How do I split a project into folders, so that I find things again and nothing gets tangled?

**The short answer:** One folder per responsibility, inside `src/<package>`. HTTP on the outside, database on the other
side, and your real knowledge (measurement files, rules) in the middle, knowing neither of them. Imports point inwards
only.

## Index

- [The picture](#the-picture)
- [Module, package, project](#module-package-project)
- [Why an empty init file](#why-an-empty-init-file)
- [Why a src folder](#why-a-src-folder)
- [pyproject.toml line by line](#pyprojecttoml-line-by-line)
- [The uv commands you need](#the-uv-commands-you-need)
- [The layers](#the-layers)
- [A structure for FLAME-Tool](#a-structure-for-flame-tool)
- [Where the MF4 analysis goes](#where-the-mf4-analysis-goes)
- [Who may import whom](#who-may-import-whom)
- [What Git must not see](#what-git-must-not-see)
- [From flat to src](#from-flat-to-src)
- [An analogy](#an-analogy)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart TD
    API["api: HTTP, status codes"] --> SVC["services: one function per use case"]
    SVC --> REP["repositories: queries"]
    REP --> DB["db: tables, connection"]
    SVC --> CORE["pure core: mf4, rules<br/>no HTTP, no SQL"]
    API --> SCH["schemas: Pydantic models"]
    SVC --> SCH
```

Text version: `api` calls `services`. A service uses `repositories` for stored data and the pure core for thinking. No
arrow ever points back up. So the core can be tested without a server and without a database.

## Module, package, project

Three words for three sizes:

| Word | What it is | Example |
|---|---|---|
| **module** | one `.py` file | `fees.py` |
| **package** | a folder with modules and an `__init__.py` | `domain/` |
| **project** | everything in the repository, described by `pyproject.toml` | `example_bookshelf/` |

`from bookshelf.domain.fees import late_fee` reads: in the package `bookshelf`, in its sub-package `domain`, in the module
`fees`, take `late_fee`.

A repository name may contain a hyphen (`FLAME-Tool`). A package name may not, because `import flame-tool` would mean
"flame minus tool". So the package is called `flame_tool`.

## Why an empty init file

`__init__.py` says: "this folder is a package". Python runs the file once, when the package is imported for the first
time. It may be empty, because being there is its whole job.

**What happens without it?** Often nothing, which makes it confusing. Python then treats the folder as a so-called
*namespace package*. I tried out what breaks:

| Situation | With `__init__.py` | Without |
|---|---|---|
| `import tools.x` | works | works |
| `tools.__file__` | the path of the file | `None`: tools that look for it get lost |
| `uv sync` for your main package | builds | `error: ... Expected a Python module at: src\demo_app\__init__.py` |
| `tests/api/test_books.py` and `tests/db/test_books.py` | both run | `import file mismatch`: pytest stops |
| An empty folder that was left over | cannot be imported by accident | can be imported, and hides the real problem |

So: **every folder with Python code gets an `__init__.py`.** Better than an empty file is one line that says what the
folder is for. In the example project:

```python
"""Database access: the only package that builds queries. It never commits."""
```

That line is the first thing you see when you hover over the package in VS Code.

**What else can be in there?** Short names for users of the package (`from .engine import run_rules`). Keep it to that.
Code in `__init__.py` runs on every import, and it is a popular place for circular imports.

## Why a src folder

There are two ways to lay out a project:

```text
FLAT                                 SRC
project/                             project/
├── pyproject.toml                   ├── pyproject.toml
├── bookshelf/                       ├── src/
│   └── __init__.py                  │   └── bookshelf/
└── tests/                           │       └── __init__.py
                                     └── tests/
```

When you run `python -m pytest`, Python puts the **current folder** on its search path. In the flat layout it finds
`bookshelf/` there, whether the package is installed or not. The test is green on your computer, and the program fails on
the server, because something was never packaged.

With `src/`, the current folder does not contain the package. Python can only find it when it is really installed. The same
test, with a package that was **not** installed:

```text
flat:  1 passed                                              ← looks fine, is not
src:   ModuleNotFoundError: No module named 'shelf'          ← tells you now, not on the server
```

`uv sync` installs your package in **editable** mode: it does not copy your files, it only writes a note with the path to
`src`. That is why your changes work at once, without installing again:

```text
.venv\Lib\site-packages\demo_app.pth  →  C:\...\demo-app\src
```

Since version 0.12, `uv init` creates the `src` layout by itself. Older versions create a `main.py` next to
`pyproject.toml` and no package. How to change that is shown [below](#from-flat-to-src).

## pyproject.toml line by line

One file describes the project for all tools. This is the one from the example:

```toml
[project]
name = "bookshelf"
version = "0.1.0"
description = "Example for the FastAPI guide: a small library API on PostgreSQL"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
    "alembic>=1.20",
    "fastapi[standard]>=0.170",
    "psycopg[binary]>=3.3",
    "pydantic-settings>=2.16",
    "sqlalchemy>=2.1",
]

[dependency-groups]
dev = [
    "httpx2>=2.18",
    "pytest>=9.2",
    "pytest-cov>=7.1",
    "ruff>=0.17",
]
# Only the guide's notebooks need these.
notebooks = [
    "asammdf>=8.8",
    "ipykernel>=7.4",
    "pwdlib[argon2]>=0.4",
    "pyjwt>=2.15",
]

[build-system]
requires = ["uv_build>=0.10,<0.15"]
build-backend = "uv_build"

[tool.uv]
default-groups = ["dev", "notebooks"]

[tool.fastapi]
entrypoint = "bookshelf.main:app"

[tool.pytest]
testpaths = ["tests"]
addopts = ["-ra", "--strict-markers"]
markers = ["db: needs a running PostgreSQL"]

[tool.ruff]
line-length = 100
```

| Part | Meaning |
|---|---|
| `[project] dependencies` | what the program needs to **run**. `>=0.170` means "this version or newer" |
| `[dependency-groups] dev` | what only **you** need: tests, linter. Not installed on a server |
| `[build-system]` | how to make a package out of `src/`. **Without it, uv does not install your package**, and `import` fails |
| `[tool.fastapi] entrypoint` | where `app` is, so that `fastapi dev` needs no path |
| `[tool.pytest]` | where the tests are. `--strict-markers` turns a mistyped marker into an error |
| `[tool.ruff]` | only the line length. The rules are Ruff's own defaults, about 400 checks. In older projects you will see a list such as `select = ["E", "F", "I"]`. Today, such a list often checks **less** than the defaults |

`pyproject.toml` says what you **want** ("FastAPI 0.170 or newer"). `uv.lock` says what you **got** ("exactly 0.170.8,
with these 118 other packages"). Commit both. Then everybody, including the automatic tests on GitHub, works with the same
versions.

## The uv commands you need

| Command | What it does |
|---|---|
| `uv sync` | make `.venv` match `uv.lock`: install, update, remove |
| `uv add fastapi` | write it into `pyproject.toml`, update the lock file, install it |
| `uv add --dev pytest` | the same, but for the `dev` group |
| `uv remove httpx` | the opposite |
| `uv run pytest` | sync first, then run the command inside `.venv` |
| `uv run python -m flame_tool.worker` | run a module of your package. `-m` = "by its package name, not by its path" |
| `uv lock --upgrade-package fastapi` | take a newer version of one package |
| `uv sync --no-dev` | without the `dev` group, for a server |

You never need to activate `.venv`. `uv run` finds it.

If `uv --version` shows something older than 0.12, update it. `uv self update` only works if uv was installed with its
own installer. If you installed it with pip, the answer is an error, and this is the right command:

```powershell
py -m pip install --upgrade uv
```

`py` starts the newest Python on Windows, `-m pip` runs its installer, `--upgrade` replaces the old version.

## The layers

Take one request, `POST /v1/books`, and follow it through the example project:

| Layer | Its only job | It must not | In the example |
|---|---|---|---|
| **api** | read HTTP, call one service, choose the status code | contain SQL or business rules | [api/v1/books.py](example_bookshelf/src/bookshelf/api/v1/books.py) |
| **schemas** | describe JSON that comes in and goes out | know the database | [schemas/books.py](example_bookshelf/src/bookshelf/schemas/books.py) |
| **services** | carry out one use case, and commit | know about HTTP | [services/books.py](example_bookshelf/src/bookshelf/services/books.py) |
| **repositories** | build and run queries | commit, or decide anything | [repositories/books.py](example_bookshelf/src/bookshelf/repositories/books.py) |
| **db** | tables and connection | contain logic | [db/models.py](example_bookshelf/src/bookshelf/db/models.py) |
| **domain** (the core) | think: calculate, judge | import FastAPI or SQLAlchemy | [domain/fees.py](example_bookshelf/src/bookshelf/domain/fees.py) |

Other projects use other names for the same layers:

| Here | You may also read |
|---|---|
| `api` | routers, endpoints, controllers, views |
| `services` | core, logic, use cases |
| `repositories` | cruds, crud, dao, queries |
| `schemas` | dto, serializers |
| `db/models` | models, entities, tables |

**One folder per layer, or one folder per topic?** In a large system with many topics, each topic often gets its own folder
with its own routers, cruds and schemas. That keeps teams out of each other's way. With one topic, as in your project,
folders per layer are simpler. Both are normal. Pick one, and do not mix them.

**When is a service too much?** `list_books` in the example goes from the endpoint straight to the repository. There is
nothing to decide and nothing to commit, so a service would only pass values on. Layers should save work, not make it.

## A structure for FLAME-Tool

A suggestion, with the work package that creates each part. **Create a folder when you need it.** Empty folders for later
are a plan, not a project.

```text
FLAME-Tool/
├── pyproject.toml, uv.lock, .python-version      P0   what the project is and needs
├── .gitignore                                    P0   before the first commit!
├── README.md, LICENSE                            P0
├── docs/
│   └── synthetic-data.md                         P0   which signals, which faults
├── .env.example                                  P2   names of the settings, no secrets
├── .env                                          P2   real values, never committed
├── compose.yaml                                  P2   PostgreSQL for development
├── alembic.ini, migrations/                      P2   the history of the tables
├── data/                                         P1   generated files and uploads, never committed
├── src/flame_tool/
│   ├── __init__.py                               P0
│   ├── mf4/                                      P1   the core, part 1
│   │   ├── __init__.py
│   │   ├── generator.py                               make synthetic files with known faults
│   │   └── parser.py                                  a file in, a summary per channel out
│   ├── config.py                                 P2
│   ├── db/  repositories/                        P2
│   ├── rules/                                    P3   the core, part 2: one module per kind of rule
│   ├── main.py, errors.py                        P4
│   ├── api/  schemas/  services/                 P4
│   └── worker.py                                 P5
├── tests/
│   ├── conftest.py                                    shared fixtures
│   ├── unit/                                     P0   mf4 and rules: fast, no database
│   ├── db/                                       P2   needs PostgreSQL
│   └── api/                                      P4   the whole app
└── bruno/                                        P4   requests to click on
```

## Where the MF4 analysis goes

Into the middle, and as far away from FastAPI as possible. That is the most important decision in this structure:

```mermaid
flowchart LR
    F["a file on disk"] --> P["mf4/parser"]
    P -->|"plain Python objects"| R["rules/"]
    R -->|"plain Python objects"| S["service"]
    S --> D[("PostgreSQL")]
    A["api or worker"] --> S
```

Text version: the parser takes a path and returns ordinary Python objects. The rules take numbers and return findings.
Only the service knows that there is a database, and only the api knows that there is HTTP.

Four rules that keep it clean:

1. **`mf4/` and `rules/` never import** `fastapi`, `sqlalchemy` or `flame_tool.db`.
2. **asammdf stays inside `mf4/`.** What leaves the folder is your own small classes (a dataclass per summary), not asammdf
   objects. If the library changes, you repair one folder.
3. **A rule gets numbers, not a file.** `timestamps` and `samples` as arrays, plus its parameters. Then a test needs five
   numbers instead of an MF4 file.
4. **The test for good structure:** can you use the parser and the rules in a notebook, with no server and no database?
   If yes, the worker of P5 can use them as well, without a change.

This idea has a name: **functional core, imperative shell**. The core thinks, the shell touches the world.

## Who may import whom

```text
api ──► services ──► repositories ──► db
 │          │
 │          └──────► mf4, rules          (the core imports nobody above)
 └──► schemas ◄── services
```

If you break this, Python answers sooner or later with a **circular import**:

```text
ImportError: cannot import name 'ay' from partially initialized module 'a'
(most likely due to a circular import)
```

`a` needs `b`, `b` needs `a`, and one of them is only half loaded. Do not hide it by moving the import into a function.
Ask which of the two is the lower layer, and let only the upper one import the lower one. If both need the same thing, it
belongs into a third module.

## What Git must not see

```text
# .gitignore
.env                 secrets
.venv/               can be rebuilt from uv.lock
__pycache__/         made by Python
.pytest_cache/
.ruff_cache/
.coverage
data/                generated files and uploads
*.mf4
```

(The explanations on the right are for you. In the real file, a comment needs its own line that starts with `#`.)

Write this file **before** the first `git add`. Git keeps everything it has ever seen, even after you delete it. A secret
that was pushed once must be changed, not only removed.

If this guide stays in your repository, tell the tools to leave it alone. Add to your `pyproject.toml`:

```toml
[tool.pytest]
testpaths = ["tests"]                       # do not collect the tests of the example project

[tool.ruff]
extend-exclude = ["z_AI_FAST_API_Guide"]    # do not lint the guide
```

If it should **not** be public, write the line `z_AI_FAST_API_Guide/` into the file `.git/info/exclude`. This file works like
`.gitignore`, but only on your computer. Do it before the first `git add .`, because that command takes everything it finds.

### Your e-mail address is public too

Git writes your name and your e-mail address into every commit. In a public repository, everybody can read them. Look before
your first commit:

```powershell
git config user.email                                   # which address will be used?
git config --local user.email "your-noreply-address"    # change it
```

| Part | Meaning |
|---|---|
| `config` | read a setting of Git, or write it, if a value follows |
| `--local` | only for this repository. `--global` would change it for all of them |

GitHub has an address for this purpose. You find it in your GitHub settings under **Emails**. It ends with
`@users.noreply.github.com`.

## From flat to src

`uv init` before version 0.12 leaves you with a `main.py` in the top folder and a `pyproject.toml` without
`[build-system]`. This turns it into a real package:

1. Create the folder `src/flame_tool` with an `__init__.py` in it.
2. Delete the `main.py` in the top folder. It only prints a greeting.
3. Add to `pyproject.toml`:

```toml
[build-system]
requires = ["uv_build>=0.10,<0.15"]
build-backend = "uv_build"
```

4. Add the tools for development, then check that Python finds your package:

```powershell
uv add --dev pytest ruff
uv run python -c "import flame_tool; print(flame_tool.__file__)"
```

The printed path must end with `src\flame_tool\__init__.py`. If you get `ModuleNotFoundError`, the `[build-system]` part
is missing or the folder has the wrong name.

> **Look at `authors` before you push.** `uv init` copies your name and e-mail address from the Git settings into
> `pyproject.toml`. In a public repository, everybody can read them.

## An analogy

A restaurant. Guests (clients) only talk to the waiter (api). The waiter gives the order to the chef (service). The chef
sends somebody to the storeroom (repository), and uses recipes (the core). The recipes do not know who ordered, or where
the tomatoes are kept.

Where the analogy breaks: in a small restaurant, the chef also carries plates. In code, such shortcuts are easy to take and
hard to undo.

## What can go wrong

| You see | Reason | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'flame_tool'` | the package is not installed: no `[build-system]`, or no `uv sync` | see [From flat to src](#from-flat-to-src) |
| The same error after `python src/flame_tool/main.py` | started by path, so Python does not know the package | `uv run python -m flame_tool.main` |
| `ImportError: attempted relative import with no known parent package` | also started by path | the same |
| `AttributeError: module 'logging' has no attribute 'basicConfig'` | your own file is called `logging.py` and hides the real one | rename it. Never use names of libraries: `logging`, `types`, `fastapi`, `test` |
| `import file mismatch` in pytest | two test files with the same name, and no `__init__.py` | add `__init__.py` to the test folders |
| The tests of the example project run with yours | pytest searches everywhere | `testpaths = ["tests"]` |

## Try it

```powershell
cd z_AI_FAST_API_Guide\example_bookshelf
uv run python -c "import bookshelf, bookshelf.domain.fees as f; print(bookshelf.__file__); print(f.MAX_FEE)"
```

Then open three files side by side: `api/v1/books.py`, `services/books.py` and `repositories/books.py`. Follow
`create_book` through all three, and say for each line why it is in this file and not in another one.

## Recap

- `__init__.py` makes a folder a package. One line of description is better than an empty file.
- `src/` makes sure that you test the installed package, not a folder that happens to be nearby.
- `[build-system]` is what lets uv install your package.
- Imports point inwards. The MF4 and rule code in the middle knows neither HTTP nor SQL.
- Create folders when you need them.

**Explain it back:** Why should a rule receive an array of numbers instead of a file name?

Next: [05 · Settings and secrets](05_Settings_and_Secrets.md)
