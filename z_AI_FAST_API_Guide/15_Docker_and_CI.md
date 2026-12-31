# 15 · Docker and CI: run it anywhere, check it always

> Prerequisites: [06 · PostgreSQL setup](06_PostgreSQL_Setup.md), [13 · Testing](13_Testing_with_pytest.md).
> You need CI in P3 and Docker for the app in P6. Read the matching half when you get there.

**The question:** How do I make sure that my project works on other computers too, and that it still works after every
change?

**The short answer:** **CI** (continuous integration) runs your checks on a fresh computer at GitHub after every push.
**Docker** packs the program together with everything it needs, so that it runs the same way everywhere.

> **What was tested here.** The workflow and the compose files were checked against their official schemas. They were not
> run, because there is no Docker on the laptop used for this guide. The commands come from the official documentation.

## Index

- [The picture](#the-picture)
- [Part 1 CI](#part-1-ci)
- [Part 2 Docker](#part-2-docker)
- [An analogy](#an-analogy)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart LR
    Y["git push"] --> G["GitHub starts a fresh Linux computer"]
    G --> S["install: uv sync"]
    S --> L["ruff: style and typical mistakes"]
    L --> T["pytest, with a PostgreSQL container"]
    T -->|"all fine"| OK["green tick"]
    T -->|"something failed"| X["red cross, and an e-mail"]
```

Text version: every push starts an empty computer. It installs your project from the lock file and runs the checks. If it
only works on your laptop, you find out within minutes.

## Part 1 CI

### What it is good for

Your laptop knows too much: forgotten packages, old files, a `.env`. A CI computer knows only what is in Git. If the
checks are green there, a stranger can run your project as well. Recruiters see the green badge in the README before they
read a single line of code.

### The workflow

The file `.github/workflows/ci.yml` in your repository is enough. GitHub finds it by its location:

```yaml
name: CI

on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1

      - uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d # v10.4.0
        with:
          version: latest-known
          require-checksums: true

      - run: uv sync --locked
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run pytest -m "not db"
```

| Line | Meaning |
|---|---|
| `on: push, pull_request` | when it runs |
| `permissions: contents: read` | the job may read your code and nothing else. If one of the tools is hacked, it cannot change anything |
| `runs-on: ubuntu-latest` | a fresh Linux computer. So you also learn whether your code works outside Windows |
| `uses:` | a finished building block from others |
| `@3d3c42e5... # v7.0.1` | exactly this version, by its fingerprint. A version name such as `v7` could be moved to other code later |
| `run:` | an ordinary command |
| `--locked` | fail if `uv.lock` does not match `pyproject.toml`, instead of silently updating it |
| `ruff check` | looks for mistakes: unused imports, undefined names |
| `ruff format --check` | only looks whether the format is right. Without `--check`, it changes the files |
| `-m "not db"` | only tests that need no database |

That is everything P3 needs. Every step that ends with an error stops the job.

### With PostgreSQL

For P6, add a **service container**: a PostgreSQL that lives only as long as the job. Put this between `runs-on` and
`steps`, and change the last line to `uv run pytest`:

```yaml
    services:
      postgres:
        image: postgres:18
        env:
          POSTGRES_USER: flame_app
          POSTGRES_PASSWORD: only-for-ci
          POSTGRES_DB: flame_test
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    env:
      DB_HOST: 127.0.0.1
      DB_PORT: 5432
      DB_USER: flame_app
      DB_PASSWORD: only-for-ci
      API_KEY: only-for-ci
```

- `services` starts the database before the first step. `options` makes the job wait until it answers.
- `env` takes the place of `.env`. This is why a real environment variable wins over the file.
- The password may be visible here. It protects an empty database that exists for two minutes. **Real** secrets go to
  *Settings → Secrets and variables → Actions*, and are read with `${{ secrets.NAME }}`.
- Service containers need a Linux runner.

### The badge

```markdown
![CI](https://github.com/Harikalatheeswaran/FLAME-Tool/actions/workflows/ci.yml/badge.svg)
```

## Part 2 Docker

### The words

| Word | Meaning | Comparison |
|---|---|---|
| **Image** | a frozen package: small Linux, Python, your program | a recipe that is already cooked and frozen |
| **Container** | a running copy of an image | the warm meal. You can make many from one image |
| **Dockerfile** | the instructions for building an image | the recipe |
| **Volume** | storage that survives the container | the fridge |
| **Port mapping** | connects a door of your computer with a door of the container | |
| **Compose** | one file that starts several containers together | the menu |

An image does not change. A container is disposable: delete it and start a new one. Whatever must survive belongs into a
volume.

### A Dockerfile for a FastAPI app

```dockerfile
FROM python:3.12-slim-trixie
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-default-groups --no-install-project

COPY . .
RUN uv sync --locked --no-default-groups

RUN useradd --create-home app
USER app

EXPOSE 8000
CMD ["/app/.venv/bin/fastapi", "run", "--port", "8000"]
```

| Line | Why |
|---|---|
| `FROM python:3.12-slim-trixie` | start with a small Linux that has Python 3.12. `slim` leaves out what you do not need |
| `COPY --from=...uv:0.14.0` | take the program `uv` from its official image, in a fixed version |
| `WORKDIR /app` | all following commands run in this folder |
| `COPY pyproject.toml uv.lock` **first** | Docker remembers every step. As long as these two files are unchanged, it does not install the packages again |
| `--no-default-groups` | no pytest, no ruff: a server does not need them |
| `--no-install-project` | only the packages of others. Your code is not there yet |
| `COPY . .` | now your code. It changes often, so it comes late |
| `useradd`, `USER app` | do not run as administrator. If somebody breaks in, they can do less |
| `CMD` | what happens at the start. `fastapi run` listens on all addresses, which is necessary inside a container |

**The order is the trick.** What changes rarely goes to the top. With the order above, a change in your code costs a few
seconds. If `COPY . .` came first, every change would install 100 packages again.

A file `.dockerignore` keeps things out of the image:

```text
.venv
.git
.env
data
__pycache__
```

`.env` is the most important line. An image is often shared, and a secret in it is a published secret.

### API and database together

```yaml
services:
  db:
    # ... as in lesson 06, but without ports: only the api needs to reach it

  api:
    build: .
    env_file: .env
    environment:
      DB_HOST: db
      DB_PORT: 5432
    ports:
      - "127.0.0.1:8000:8000"
    depends_on:
      db:
        condition: service_healthy
```

- **`DB_HOST: db`** is the line that everybody forgets. Inside a container, `127.0.0.1` means *this container*. Other
  containers are reached by the name of their service.
- `environment` wins over `env_file`. So the same `.env` works with and without Docker.
- `depends_on` with `service_healthy` waits until PostgreSQL really answers, not only until it has been started.

For P6, think about these yourself: Who runs `alembic upgrade head`, and when? How does the worker use the same image with
another command? Which folder must be a volume, so that API and worker see the same uploaded files?

### The commands

| Command | Meaning |
|---|---|
| `docker compose up --build` | build the image again and start everything |
| `docker compose up -d` | in the background |
| `docker compose logs -f api` | follow the log of one service |
| `docker compose exec api sh` | a command line inside the running container |
| `docker compose down` | stop and remove the containers, keep the volumes |
| `docker compose down -v` | also delete the volumes, and with them the data |
| `docker image ls` | which images are there, and how large |

## An analogy

CI is a second cook, who has never been in your kitchen. You only give them the written recipe. If the dish turns out
right, the recipe is complete. Docker goes one step further: you send the finished kitchen along.

Where the analogy breaks: a cook can guess what you meant. A computer cannot, and that is an advantage.

## What can go wrong

| You see | Reason | Fix |
|---|---|---|
| Green on your laptop, red in CI | something is not in Git, or an upper/lower case mistake: Linux distinguishes `Models.py` and `models.py` | read the first red line |
| `The lockfile at uv.lock needs to be updated` | `pyproject.toml` was changed without `uv.lock` | `uv lock`, and commit it |
| CI complains about the format | nobody ran the formatter | `uv run ruff format .` before the commit |
| `Connection refused` from the API container | `DB_HOST` is `127.0.0.1` | `DB_HOST: db` |
| The browser cannot reach the container | the app listens on `127.0.0.1` inside the container | `fastapi run`, or `--host 0.0.0.0` |
| All data is gone after `down` and `up` | no volume, or the old path for PostgreSQL 18 | see [06](06_PostgreSQL_Setup.md#route-a-with-docker) |
| A change in the code has no effect | the old image is still used | `--build` |
| `permission denied` when writing a file | the user `app` does not own the folder | create the folder and `chown` it before `USER app` |

## Try it

For P3, you only need the first workflow:

1. Create `.github/workflows/ci.yml` with it. For each line, say out loud what it does. Rule 4 of your AI rule: you may
   use a draft for this, but you must be able to explain it.
2. Push, and open the tab **Actions** on GitHub.
3. Break a test on purpose, push it on a branch, and look at the red result. Then repair it.

## Recap

- CI proves that your repository is complete.
- `uv sync --locked` uses exactly the versions from your lock file.
- Image = frozen, container = running, volume = stays.
- What changes rarely goes to the top of the Dockerfile.
- Between containers, the name of the service is the address.

**Explain it back:** Why are `pyproject.toml` and `uv.lock` copied before the rest of the code?

Next: [16 · Debugging and troubleshooting](16_Debugging_and_Troubleshooting.md)
