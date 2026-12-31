# 00 · Start here

> Prerequisites: you can read and write simple Python functions. Everything else is explained.

**The question:** What is in this guide, and in which order do I read it?

**The short answer:** It teaches FastAPI and PostgreSQL from the ground up, with one small example, a library. You do
**not** read it from front to back. You read the lesson that your current work package needs, and then you build.

## Index

- [Before you read lesson 01](#before-you-read-lesson-01)
- [The picture](#the-picture)
- [Reading map](#reading-map)
- [How to learn with it](#how-to-learn-with-it)
- [Set up once](#set-up-once)
- [How every page is built](#how-every-page-is-built)
- [Versions](#versions)
- [Recap](#recap)

## Before you read lesson 01

Gate **F0** measures what you can do today, without help: a tiny notes API in 60 minutes. If you have not taken it yet,
take it **now**. After lesson 01, the result is worth nothing. The number does not matter, only the gaps that it shows.

| Your F0 score | Then |
|---|---|
| 0 to 4 | lessons 00, 01, 02 and 03, in this order |
| 5 to 7 | only the parts of 01 to 03 where you lost points |
| 8 to 10 | go to 06, 07 and 09 |

## The picture

This is what you will be able to build. The numbers are the lessons that explain each part.

```mermaid
flowchart TB
    C["Client: Bruno, tests<br/>13, 14"] -->|"HTTP: 03, key: 12"| A["FastAPI<br/>01, 02, 09"]
    A --> V["files on the disk<br/>10, 11"]
    A --> D[("PostgreSQL<br/>06, 07, 08")]
    W["worker<br/>11"] --> D
    W --> V
    S["settings: 05"] -.-> A
    P["structure: 04"] -.-> A
    I["CI and Docker: 15"] -.-> A
```

Text version: a client sends requests to the API. The API stores files on the disk and facts in the database. A worker does
the slow work. Settings, structure and CI hold everything together.

## Reading map

📄 = read, 📓 = notebook to run.

| | Lesson | The question it answers |
|---|---|---|
| 📓 | [00 · The basics](00_The_Basics.ipynb) | Which Python features does FastAPI build on? |
| 📄 | [01 · FastAPI lessons](01_FastAPI_Lessons.md) | What happens between a request and the answer? |
| 📓 | [01 · FastAPI examples](01_FastAPI_Examples.ipynb) | Does it really behave like that? |
| 📓 | [02 · Pydantic explained](02_Pydantic_Explained.ipynb) | How can I trust the data? |
| 📄 | [03 · HTTP methods and CRUD](03_HTTP_Methods_and_CRUD.md) | Which method and which status code, when? |
| 📓 | [03 · CRUD examples](03_CRUD_Examples.ipynb) | How do GET, POST, PUT, PATCH and DELETE look in code? |
| 📄 | [04 · Project structure](04_Project_Structure.md) | Where does each file go? Why `src`, why an empty `__init__.py`? |
| 📄 | [05 · Settings and secrets](05_Settings_and_Secrets.md) | What belongs in `.env`? |
| 📄 | [06 · PostgreSQL setup](06_PostgreSQL_Setup.md) | Where does the database live, and how do I get one? |
| 📄 | [07 · SQLAlchemy explained](07_SQLAlchemy_Explained.md) | How do objects become rows? Engine, session, transaction |
| 📓 | [07 · SQLAlchemy examples](07_SQLAlchemy_Examples.ipynb) | Which SQL is really sent? |
| 📄 | [08 · Alembic migrations](08_Alembic_Migrations.md) | How do I change tables that already contain data? |
| 📄 | [09 · FastAPI with PostgreSQL](09_FastAPI_with_PostgreSQL.md) | How do all layers work together? |
| 📓 | [10 · MF4 files](10_MF4_Files.ipynb) | What is inside, how do I make test files, where do I store them? |
| 📓 | [11 · Uploads and jobs](11_Uploads_and_Jobs.ipynb) | How do I accept large files and do slow work? |
| 📄 | [12 · Authentication explained](12_Authentication_Explained.md) | API key, session or JWT? |
| 📓 | [12 · JWT examples](12_JWT_Examples.ipynb) | What protects a token? |
| 📄 | [13 · Testing with pytest](13_Testing_with_pytest.md) | How do I prove that it works? |
| 📄 | [14 · Bruno](14_Bruno_API_Client.md) | How do I click on my API inside VS Code? |
| 📄 | [15 · Docker and CI](15_Docker_and_CI.md) | Does it run on other computers too? |
| 📄 | [16 · Debugging](16_Debugging_and_Troubleshooting.md) | Something is wrong. Where do I look? |
| 📄 | [17 · From lessons to FLAME-Tool](17_From_Lessons_to_FLAME_Tool.md) | How do I use all this in my project? |
| 📄 | [18 · Cheat sheet](18_Cheat_Sheet.md) | What was that command again? With all answers |

And one complete project to look at: [example_bookshelf](example_bookshelf/README.md), a small library API with
PostgreSQL, migrations, 55 tests and a Bruno collection.

**Which lesson for which work package?** See
[17 · Which lesson for which package](17_From_Lessons_to_FLAME_Tool.md#which-lesson-for-which-package). For P0, you only
need lesson 04 and the first half of 13.

## How to learn with it

```text
 read one section ──► predict what the code prints ──► run it
                                                         │
 use it in FLAME-Tool ◄── write it from memory ◄── close the page
```

1. **Predict before you run.** Being wrong is the moment when you learn something.
2. **Close the page and write it again.** If that does not work, you have read it, but not learned it.
3. **Use it in the project in the same week.** Otherwise it is gone.
4. **Do the exercises in the notebooks without AI.** They show ⬜ until your code works.

This guide does not add study hours. It takes the place of searching: use it in the hours that you already have for FastAPI
and for the project. If you notice that you are reading a third lesson without having written code, stop reading.

### What this guide does not do

It does not write FLAME-Tool for you. All examples are about a library, a coffee roaster or parcels. The generator, the
parser, the rules, the endpoints and the worker are yours. In an interview, you have to explain every line, and you can only
do that with lines you wrote yourself.

## Set up once

All notebooks and the example project share one environment. In a PowerShell window, from the top folder of the repository:

```powershell
cd z_AI_FAST_API_Guide\example_bookshelf
uv sync
```

`uv sync` reads `uv.lock`, creates the folder `.venv` and installs exactly the versions that this guide was tested with.
The finished folder has about 260 MB, so the first time takes a while. Let it finish. If it was interrupted, use
`uv sync --reinstall`: a normal `uv sync` does not notice a half-installed package.

**Choose the kernel for the notebooks:** open a notebook in VS Code, click **Select Kernel** at the top right, then
**Python Environments**, and choose the `.venv` inside `example_bookshelf`. If it is not in the list, use **Enter interpreter
path** and select `example_bookshelf\.venv\Scripts\python.exe`.

Lessons 07 and 11 also need PostgreSQL. [Lesson 06](06_PostgreSQL_Setup.md) shows how to set it up.

**To see the pages nicely** in VS Code: open a `.md` file and press **Ctrl+Shift+V**. Diagrams are drawn by VS Code itself.
You do not need another extension.

## How every page is built

```text
the question → short answer → index → picture → explanation → analogy
→ real numbers → what can go wrong → try it → recap → explain it back
```

- **Real numbers** come from programs that were run for this guide, on a laptop with 8 cores, Windows 11, Python 3.12.13 and
  PostgreSQL 18.2, on 31 December 2026. Your numbers will differ.
- **Error messages** are copied from real errors, so you can search for them.
- What was not tried out is marked. That is Docker, and the clicks in VS Code.
- **Explain it back** has an answer at the end of the [cheat sheet](18_Cheat_Sheet.md#answers-to-explain-it-back).

## Versions

The guide was tested with these versions. Newer ones will mostly work. When something looks different, the version is the
first suspect.

| Package | Version | | Package | Version |
|---|---|---|---|---|
| Python | 3.12.13 | | Alembic | 1.20.1 |
| FastAPI | 0.170.8 | | asammdf | 8.8.35 |
| Starlette | 1.11.2 | | pytest | 9.2.0 |
| Pydantic | 2.14.4 | | Ruff | 0.17.8 |
| SQLAlchemy | 2.1.10 | | PyJWT | 2.15.1 |
| psycopg | 3.3.11 | | Bruno CLI | 4.4.0 |

Much of what you find on the internet was written for older versions.
[What has changed](01_FastAPI_Lessons.md#if-you-know-an-older-version) is worth a look, if you know FastAPI from another
project.

## Recap

- Take F0 first, then read what you need, not everything.
- Predict, run, close, write again, use it.
- The library shows how it works. FLAME-Tool is your own work.

**Explain it back:** Your next work package is P1. Which lessons do you open, and which ones do you leave closed?

Next: [00 · The basics](00_The_Basics.ipynb)
