# Bookshelf API

The worked example of the [FastAPI guide](../00_Start_Here.md): a small library with books and loans.
It exists to be read, run and broken. It is not part of FLAME-Tool.

```powershell
uv sync                                  # create .venv and install everything
Copy-Item .env.example .env              # then edit the two secrets
uv run alembic upgrade head              # create the tables
uv run fastapi dev                       # http://127.0.0.1:8000/docs
uv run pytest                            # needs the bookshelf_test database
```

Set up the databases first: [06 · PostgreSQL setup](../06_PostgreSQL_Setup.md).
How the files work together: [09 · FastAPI with PostgreSQL](../09_FastAPI_with_PostgreSQL.md).
