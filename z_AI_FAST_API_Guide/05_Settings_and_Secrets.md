# 05 · Settings and secrets: what belongs in .env

> Prerequisites: [02 · Pydantic explained](02_Pydantic_Explained.ipynb), [04 · Project structure](04_Project_Structure.md).

**The question:** Where do I put the database password, and how does the program find it?

**The short answer:** Into a file called `.env`, which Git never sees. A settings class reads it at the start, checks
every value, and stops the program at once if something is missing.

## Index

- [The picture](#the-picture)
- [Why not in the code](#why-not-in-the-code)
- [Environment variables](#environment-variables)
- [The .env file](#the-env-file)
- [The settings class](#the-settings-class)
- [Fail at the start](#fail-at-the-start)
- [Making a good secret](#making-a-good-secret)
- [If a secret was committed](#if-a-secret-was-committed)
- [An analogy](#an-analogy)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart LR
    T["Real environment variables<br/>set by a server or a terminal"] -->|"1st: wins"| S["Settings class"]
    E[".env file<br/>on your computer"] -->|"2nd"| S
    D["Defaults in the code"] -->|"3rd"| S
    S -->|"checked values"| A["The program"]
    S -->|"something is missing"| X["Stop with a clear message"]
```

Text version: a real environment variable beats the `.env` file, and the file beats the default in the code. If a value
without a default is found nowhere, the program does not start.

## Why not in the code

Three things change from computer to computer: addresses, names and secrets. If they are in the code,

- everybody who can read the repository can read your password,
- your colleague has to change the code to run it,
- the same program cannot run on your laptop and on a server.

So the **code** says which settings exist. The **environment** says what their values are.

## Environment variables

Every program gets a small table of texts from the system that starts it. `PATH` is the most famous entry. In PowerShell:

```powershell
$env:DB_NAME = "bookshelf_test"     # set it, for this window only
$env:DB_NAME                        # read it
Remove-Item Env:DB_NAME             # remove it
```

It is gone when you close the window. That is practical for a quick try, and tiring for ten values. That is why there is
`.env`.

## The .env file

```ini
# Copy this file to .env and change the two secrets. Never commit .env.
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=bookshelf
DB_USER=bookshelf_app
DB_PASSWORD=change-me-locally
API_KEY=change-me-too
```

- One `NAME=value` per line. No spaces around `=`.
- Lines that start with `#` are comments.
- Names in capitals, by convention. The settings class does not care.
- Put a value in quotes if it contains `#` or spaces: `DB_PASSWORD="ab #cd"`. Without quotes, everything after a space
  and `#` is a comment, and the password becomes `ab`.

**Two files, two purposes:**

| File | Contains | Git |
|---|---|---|
| `.env` | real values | **never** |
| `.env.example` | all names, with harmless examples | yes: it tells others what they need |

## The settings class

```python
"""Settings, read from environment variables and the .env file."""

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    db_host: str = "127.0.0.1"
    db_port: int = 5432
    db_name: str = "bookshelf"
    db_user: str
    db_password: SecretStr
    api_key: SecretStr

    @property
    def database_url(self) -> URL:
        # URL.create escapes special characters in the password; an f-string would not.
        return URL.create(
            "postgresql+psycopg",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )


def get_settings() -> Settings:
    return Settings()
```

What each part does for you:

| Part | Effect |
|---|---|
| `BaseSettings` | reads values from the environment and from `.env` instead of from arguments |
| `env_file=".env"` | the file, **relative to the folder in which you start the program** |
| `extra="ignore"` | other entries in `.env` are allowed. The default is to refuse them |
| `db_port: int = 5432` | the text from the file becomes a number. Without an entry, 5432 is used |
| `db_user: str` | no default, so it is required |
| `SecretStr` | shows `**********` when it is printed or logged |
| `database_url` | builds the address in one place, with the password escaped correctly |

Why several entries instead of one long `DATABASE_URL`? A password with `@` or `/` breaks a URL that was put together by
hand:

```text
postgresql+psycopg://user:p@ss/word@localhost:5432/db

what you meant:   host = localhost    password = p@ss/word
what is read:     host = ss           password = p          database = word@localhost:5432/db
```

`URL.create(...)` avoids that. Both styles are common, and you will see `DATABASE_URL` on many hosting platforms.

## Fail at the start

When the settings are read at the start, a mistake shows up within a second, with a name:

```text
pydantic_core._pydantic_core.ValidationError: 3 validation errors for Settings
db_user
  Field required [type=missing, input_value={}, input_type=dict]
```

The alternative is `os.getenv("DB_USER")` somewhere deep in the code. It returns `None`, nobody notices, and the first
request of the day fails with a message about something else.

In the example, the settings are a dependency with `scope="lifespan"`. FastAPI reads them once at the start. Tests replace
them with other values, without touching `.env`. See [api/deps.py](example_bookshelf/src/bookshelf/api/deps.py) and
[tests/conftest.py](example_bookshelf/tests/conftest.py).

## Making a good secret

Do not invent one. Let the computer do it:

```powershell
uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
```

`secrets` is Python's random generator for security. `32` is the number of random bytes, and `urlsafe` means that the
43 characters can be used in a URL or a header without problems. The normal `random` module is predictable: good for
games, never for keys.

## If a secret was committed

It happens to everybody once. The order matters:

1. **Change the secret.** Now, before anything else. From the moment it was pushed, it is public. Programs search GitHub
   for keys day and night.
2. Remove it from the file, and add the file to `.gitignore`.
3. Only then think about cleaning the history. It is optional, because the old secret is already worthless.

`git rm --cached .env` stops Git from following the file, but keeps it on your disk. `--cached` means "only in Git".

## An analogy

A coffee machine in an office. How it works is printed in the manual, and everybody may read that (the code). The code for
the service menu is on a note in the drawer of the technician (`.env`). The manual says "enter the service code here", but
not which one (`.env.example`).

Where the analogy breaks: a note in a drawer can be taken by one person. A key on GitHub can be copied by thousands within
minutes.

## What can go wrong

| You see | Reason | Fix |
|---|---|---|
| `Field required`, although `.env` is correct | the program was started in another folder, so it looks for `.env` there | start it in the project folder |
| `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff` | `.env` was written with `>` in Windows PowerShell 5.1, which saves as UTF-16 | create and edit it in VS Code |
| `Extra inputs are not permitted` | `.env` has entries that the class does not know | `extra="ignore"` |
| The change in `.env` has no effect | the settings were read at the start | restart the server. Auto-reload only watches `.py` files |
| Still the old value after a restart | a real environment variable with the same name is set, and it wins | `Remove-Item Env:DB_NAME`, or a new terminal |
| The password is in the log | it is a `str` | `SecretStr` |

## Try it

```powershell
cd z_AI_FAST_API_Guide\example_bookshelf
Copy-Item .env.example .env
uv run python -c "from bookshelf.config import get_settings; s = get_settings(); print(s); print(s.database_url)"
```

Both lines hide the password. Now set `$env:DB_NAME = "somewhere_else"`, run the last line again, and explain the result.
Clean up with `Remove-Item Env:DB_NAME`.

## Recap

- The code names the settings, `.env` holds the values, `.env.example` tells others what they need.
- Order: real environment variable, then `.env`, then default.
- Read everything at the start, and stop if something is missing.
- A secret that was pushed must be changed.

**Explain it back:** Why is it better that the program refuses to start than that it uses an empty password?

Next: [06 · PostgreSQL setup](06_PostgreSQL_Setup.md)
