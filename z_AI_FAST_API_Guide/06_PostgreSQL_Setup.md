# 06 · PostgreSQL setup: a database for your project

> Prerequisites: [05 · Settings and secrets](05_Settings_and_Secrets.md).

**The question:** Where does the database live, and how do I get one that my program can use?

**The short answer:** PostgreSQL is a separate program that runs next to yours. Its data is **not** in the repository.
The repository contains everything that is needed to build the database again: the setup file, the migrations and an
example of the settings.

## Index

- [The picture](#the-picture)
- [Does the database belong in the repository](#does-the-database-belong-in-the-repository)
- [The words](#the-words)
- [Two ways to get a server](#two-ways-to-get-a-server)
- [Route A with Docker](#route-a-with-docker)
- [Route B with an installed PostgreSQL](#route-b-with-an-installed-postgresql)
- [Check it from Python](#check-it-from-python)
- [psql in five minutes](#psql-in-five-minutes)
- [Save and restore](#save-and-restore)
- [An analogy](#an-analogy)
- [Real numbers](#real-numbers)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart LR
    subgraph REPO["In the repository (Git)"]
        C["compose.yaml"]
        M["migrations/"]
        X[".env.example"]
    end
    subgraph PC["Only on your computer"]
        E[".env: password"]
        P["PostgreSQL server<br/>port 5432"]
        V[("data folder or volume")]
    end
    API["Your API"] -->|"127.0.0.1:5432"| P
    P --> V
    E --> API
    M -->|"alembic upgrade head"| P
```

Text version: Git holds the instructions. Your computer holds the password, the running server and its data. Your API
reaches the server through a port, like a website.

## Does the database belong in the repository

No. Here is what goes where:

| Thing | In Git? | Why |
|---|---|---|
| The data files of PostgreSQL | **no** | large, binary, different after every query, and they may contain private data |
| `.env` with the password | **no** | secret |
| `compose.yaml`: which PostgreSQL, which port | yes | everybody gets the same server |
| `migrations/`: how to build the tables | yes | everybody gets the same tables |
| `.env.example` | yes | shows which settings are needed |
| Your MF4 files | **no** | generate them again with your script |

A useful test: delete the whole database and build it again with two commands. If that works, everything important is in
Git.

SQLite is different: there, the database is a single file inside your project. That is practical for small tools. For a
service with a worker you want PostgreSQL: several programs can write at the same time, and it has row locks and `JSONB`.

## The words

```text
Server (cluster)            one running PostgreSQL, one port
├── Role                    a user with a password and rights
└── Database  bookshelf     your project
    └── Schema  public      a folder for tables. "public" is the default
        ├── Table  book
        └── Table  loan
```

An address contains all of it:

```text
postgresql+psycopg://bookshelf_app:secret@127.0.0.1:5432/bookshelf
└───┬────┘ └──┬──┘   └─────┬─────┘ └─┬──┘ └───┬───┘ └─┬┘ └───┬───┘
 database   driver        role   password    host   port  database
```

The **driver** is the Python library that speaks PostgreSQL's language. `psycopg` is version 3. In older projects you will
find `psycopg2`.

## Two ways to get a server

| | Route A: Docker | Route B: installed on Windows |
|---|---|---|
| What it is | PostgreSQL in a closed box (container) | a normal Windows service |
| Start again from zero | one command | drop and create the database |
| Same version as everybody else | yes, it is in `compose.yaml` | only if you take care of it |
| Needed later in the project | yes: P6 packs the API into a container | no |
| Needs | Docker Desktop | administrator rights once |

Your plan says Docker for P2. If Docker is not installed yet, but PostgreSQL is, start with route B today. Your code does
not notice the difference: only `.env` changes.

> Docker Desktop is free for personal use, education and small companies. Large companies need a paid subscription. Check
> which of these you are.

## Route A with Docker

`compose.yaml` describes the server. This is the one from the example project:

```yaml
# PostgreSQL for development. The API itself runs outside, with `uv run fastapi dev`.
# The values come from .env in the same folder.
services:
  db:
    image: postgres:18
    environment:
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
      POSTGRES_DB: ${DB_NAME}
    ports:
      - "127.0.0.1:${DB_PORT}:5432"
    volumes:
      # Since PostgreSQL 18 the path is /var/lib/postgresql, without /data.
      - db_data:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 3s
      retries: 10

volumes:
  db_data:
```

| Line | Meaning |
|---|---|
| `image: postgres:18` | take the official PostgreSQL 18. Never write `latest`: one day it becomes a new major version, which cannot read your old data |
| `environment` | name, password and database for the first start. Compose takes the values from `.env` |
| `"127.0.0.1:${DB_PORT}:5432"` | left: door on your computer. Right: door inside the container. With `127.0.0.1` in front, only your own computer can reach it |
| `db_data:/var/lib/postgresql` | keep the data in a volume, outside the container |
| `healthcheck` | ask every 5 seconds whether PostgreSQL is ready |

> **Many examples on the internet are wrong for version 18.** Until version 17, the volume belonged to
> `/var/lib/postgresql/data`. Since version 18 it is `/var/lib/postgresql`. With the wrong path, everything seems to work,
> and your data is gone when the container is created again.

```powershell
docker compose up -d                    # start. -d = in the background
docker compose ps                       # is it "healthy"?
docker compose logs -f db               # read the log. -f = keep following, Ctrl+C to stop
docker compose exec db psql -U bookshelf_app -d bookshelf    # open psql inside the container
docker compose exec db createdb -U bookshelf_app bookshelf_test    # a second database for the tests
docker compose stop                     # stop, keep everything
docker compose down                     # remove the container, keep the data
docker compose down -v                  # remove the data as well. -v = volumes. No way back!
```

The user from `POSTGRES_USER` is an administrator inside the container. For development that is fine.

The environment values only count at the **first** start, when the volume is still empty. If you change the password in
`.env` later, the old one stays valid, until you change it in the database or delete the volume.

*These Docker commands were checked against the official documentation. They were not run for this page, because Docker is
not installed on the laptop used for it. Everything in route B was run.*

## Route B with an installed PostgreSQL

Is it running? Look at the services, and at the port:

```powershell
Get-Service *postgres*
Get-NetTCPConnection -LocalPort 5432 -State Listen
```

The tools (`psql`, `createdb`, `pg_dump`) are in the `bin` folder of the installation. If `psql` is "not recognized", add
the folder to the search path of this window. The first line finds it for you:

```powershell
$service = Get-CimInstance Win32_Service -Filter "Name LIKE 'postgresql%'"
$bin = Split-Path ($service.PathName -split '"')[1]
$env:Path += ";$bin"
psql --version
```

Now create a user for your program and two databases. Log in as the administrator `postgres`, with the password you chose
during the installation:

```powershell
psql -h 127.0.0.1 -p 5432 -U postgres -d postgres
```

| Flag | Meaning |
|---|---|
| `-h` | host: on which computer |
| `-p` | port |
| `-U` | user (role). A capital U |
| `-d` | database to connect to |

```sql
CREATE ROLE bookshelf_app WITH LOGIN PASSWORD 'change-me-locally';
CREATE DATABASE bookshelf      OWNER bookshelf_app;
CREATE DATABASE bookshelf_test OWNER bookshelf_app;
\q
```

- `LOGIN` allows this role to connect.
- `OWNER` matters. Since version 15, a normal user may not create tables in a database that belongs to somebody else. You
  would get `ERROR: permission denied for schema public`.
- The role can do everything in its own two databases, and nothing in others. So a mistake in your program cannot damage
  anything else. Do not let your program log in as `postgres`.

## Check it from Python

With `.env` in place:

```powershell
cd z_AI_FAST_API_Guide\example_bookshelf
uv run python -c "from sqlalchemy import create_engine, text; from bookshelf.config import get_settings; print(create_engine(get_settings().database_url).connect().execute(text('select version()')).scalar())"
```

```text
PostgreSQL 18.2 on x86_64-windows, compiled by msvc-19.44.35222, 64-bit
```

Now create the tables of the example project and look at them:

```powershell
uv run alembic upgrade head
psql -h 127.0.0.1 -U bookshelf_app -d bookshelf -c "\dt"
```

## psql in five minutes

`psql` is the command line of PostgreSQL. Commands with a backslash are for `psql` itself, everything else is SQL.

| Command | Shows |
|---|---|
| `\l` | all databases |
| `\c bookshelf` | connects to another database |
| `\dt` | all tables |
| `\d book` | one table: columns, indexes, constraints |
| `\du` | all roles |
| `\conninfo` | where you are connected, and as whom |
| `\x` | long rows one below the other. The same command switches it off |
| `\timing` | how long each query takes |
| `\q` | quit |

- SQL ends with a **semicolon**. If the prompt changes from `=#` to `-#`, psql is still waiting for it.
- `-c "..."` runs one command and quits. `-f file.sql` runs a file.
- `-v ON_ERROR_STOP=1` stops at the first error. Always use it with `-f`, or the rest of the file runs anyway.

This is what `\d book` shows for the example project. Read it once, line by line. Every part comes from
[db/models.py](example_bookshelf/src/bookshelf/db/models.py):

```text
                                       Table "public.book"
   Column   |           Type           | Collation | Nullable |             Default
------------+--------------------------+-----------+----------+----------------------------------
 id         | integer                  |           | not null | nextval('book_id_seq'::regclass)
 isbn       | character varying(13)    |           | not null |
 title      | character varying(200)   |           | not null |
 author     | character varying(100)   |           | not null |
 year       | integer                  |           | not null |
 copies     | integer                  |           | not null |
 details    | jsonb                    |           | not null |
 created_at | timestamp with time zone |           | not null | now()
Indexes:
    "pk_book" PRIMARY KEY, btree (id)
    "ix_book_author" btree (author)
    "uq_book_isbn" UNIQUE CONSTRAINT, btree (isbn)
Check constraints:
    "ck_book_copies_not_negative" CHECK (copies >= 0)
Referenced by:
    TABLE "loan" CONSTRAINT "fk_loan_book_id_book" FOREIGN KEY (book_id) REFERENCES book(id) ON DELETE RESTRICT
```

## Save and restore

```powershell
pg_dump -h 127.0.0.1 -U bookshelf_app -d bookshelf -F c -f bookshelf.dump
pg_restore -h 127.0.0.1 -U bookshelf_app -d bookshelf --clean --if-exists bookshelf.dump
```

`-F c` = custom format, compressed. `-f` = file. `--clean --if-exists` = remove the old tables first, without complaining
if there are none.

## An analogy

PostgreSQL is a warehouse in another building. Your program sends orders through a window with a number (the port). The
warehouse keeps its own books, checks every order against its rules, and serves many customers at the same time. What is in
your repository is the building plan, not the building.

Where the analogy breaks: a warehouse cannot be torn down and rebuilt in a few seconds. Your development database can, and
you should not be afraid of it.

## Real numbers

| What | Time |
|---|---:|
| First connection with password check | about 200 ms |
| Next query on the same connection | 0.3 ms |
| Connection to `localhost` when the server only listens on `127.0.0.1` | **2.1 s** |

The first two lines are the reason for connection pools: connecting is the expensive part, so you do it once and keep the
connection. The third line is a trap on Windows. `localhost` first means the newer address `::1`. If nobody answers there,
two seconds pass before `127.0.0.1` is tried. Write `127.0.0.1`.

*(Laptop with 8 cores, Windows 11, PostgreSQL 18.2, 2026-12-31.)*

## What can go wrong

| You see | Reason | Fix |
|---|---|---|
| `Connection refused ... Is the server running` | not started, or another port | `docker compose ps`, or `Get-Service *postgres*`; compare `DB_PORT` |
| `password authentication failed for user "x"` | wrong password, **or the role does not exist**: PostgreSQL does not say which | `\du` as administrator |
| `database "x" does not exist` | a typo, or not created yet | `\l` |
| `permission denied for schema public` | the database belongs to another role | `ALTER DATABASE bookshelf OWNER TO bookshelf_app;` |
| `port is already allocated` with Docker | an installed PostgreSQL already uses 5432 | `DB_PORT=5433` in `.env`. Both can run side by side |
| New password in `.env`, but the old one is valid | the volume was already set up | `ALTER ROLE bookshelf_app PASSWORD '...';` |
| Every connection takes two seconds | `localhost` | `127.0.0.1` |
| psql shows `-#` and does nothing | the semicolon is missing | type `;` and press Enter |

## Try it

1. Create the role and both databases, by route A or B.
2. Run the check from Python.
3. Run `uv run alembic upgrade head`, then `\d loan`. Find the foreign key.
4. Run `uv run pytest` in `example_bookshelf`. All tests should pass. Now you know that everything is set up.

For your own project, do the same with the names `flame_app`, `flame` and `flame_test`.

## Recap

- The server and its data live outside the repository. The instructions to build them live inside.
- One role per project, owner of its own databases. Never the administrator.
- A second database for tests, with a name that ends in `_test`.
- `127.0.0.1`, not `localhost`.

**Explain it back:** Somebody clones your repository. Which commands bring them to an empty but correct database?

Next: [07 · SQLAlchemy explained](07_SQLAlchemy_Explained.md)
