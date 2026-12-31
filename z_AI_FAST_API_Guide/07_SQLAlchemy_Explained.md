# 07 · SQLAlchemy explained: engine, session, transaction

> Prerequisites: [06 · PostgreSQL setup](06_PostgreSQL_Setup.md). You have seen `SELECT`, `INSERT` and `JOIN` before.

**The question:** How do Python objects become rows in a table, and who decides when they are really saved?

**The short answer:** The **engine** holds the connections. A **session** collects your changes. A **transaction** makes
them final all together, or not at all. You decide when, with `commit()`.

This page is the preparation for gate **F2**: engine and session, transactions, N+1. The fourth topic, the limits of
Alembic, comes in [lesson 08](08_Alembic_Migrations.md).

## Index

- [The picture](#the-picture)
- [Tables, rows and relations](#tables-rows-and-relations)
- [A class for every table](#a-class-for-every-table)
- [Engine and session](#engine-and-session)
- [Transactions](#transactions)
- [The states of an object](#the-states-of-an-object)
- [Asking questions](#asking-questions)
- [The N plus 1 problem](#the-n-plus-1-problem)
- [Two at the same time](#two-at-the-same-time)
- [Indexes](#indexes)
- [An analogy](#an-analogy)
- [Real numbers](#real-numbers)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart TD
    A["App starts"] --> E["Engine: one for the whole app"]
    E --> P["Pool: 5 to 15 open connections"]
    R1["Request 1"] --> S1["Session 1"]
    R2["Request 2"] --> S2["Session 2"]
    S1 -->|"borrows"| P
    S2 -->|"borrows"| P
    P --> D[("PostgreSQL")]
```

Text version: one engine for the app, one session for each request. A session borrows a connection from the pool when it
needs one, and gives it back at the end.

## Tables, rows and relations

A **table** is a list of things of the same kind. A **row** is one thing. The rules of a table are called
**constraints**, and PostgreSQL enforces them, whatever your program does:

```mermaid
erDiagram
    BOOK ||--o{ LOAN : "is lent in"
    BOOK {
        int id PK
        varchar isbn UK
        varchar title
        int copies "check: not negative"
        jsonb details
    }
    LOAN {
        int id PK
        int book_id FK
        varchar borrower
        date due_on
        timestamptz returned_at "empty while on loan"
    }
```

Text version: one book has many loans. Every loan belongs to exactly one book, through `book_id`.

| Constraint | Promise | Example |
|---|---|---|
| **Primary key** (PK) | identifies one row, never empty, never twice | `id` |
| **Foreign key** (FK) | the row it points to exists | `loan.book_id` → `book.id` |
| **Unique** (UK) | no value twice | `isbn` |
| **Not null** | never empty | `title` |
| **Check** | your own condition | `copies >= 0` |

**Why not check all this in Python?** You do both. Python gives friendly messages. The database gives a guarantee, even
when two requests arrive at the same moment, when a script goes around your API, or when you have a bug.

Four choices of types that save trouble later:

- `timestamptz` (`DateTime(timezone=True)`) for moments. It stores the exact moment. How it is displayed depends on the
  time zone of the connection. A `timestamp` without zone does not know which 10 o'clock it means.
- `numeric` (`Decimal`) for money, `double precision` (`float`) for measurements.
- `jsonb` for data whose shape differs from row to row. Not as an excuse to avoid designing a table: what you often filter
  by deserves its own column.
- `text` or `varchar(200)`: equally fast in PostgreSQL. The length is only a rule.

## A class for every table

SQLAlchemy is an **ORM**, an object-relational mapper: a class stands for a table, an object for a row, an attribute for a
column.

```python
class Book(Base):
    __tablename__ = "book"
    __table_args__ = (CheckConstraint("copies >= 0", name="copies_not_negative"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    isbn: Mapped[str] = mapped_column(String(13), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    author: Mapped[str] = mapped_column(String(100), index=True)
    year: Mapped[int]
    copies: Mapped[int]
    details: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # passive_deletes="all": let PostgreSQL's foreign key decide what happens on delete.
    loans: Mapped[list["Loan"]] = relationship(back_populates="book", passive_deletes="all")
```

- `Mapped[str]` is a column that must not be empty. `Mapped[datetime | None]` may be empty.
- `mapped_column(...)` adds what the type cannot say: length, unique, index, default.
- `server_default=func.now()` lets the **database** fill in the value. `default=...` lets **Python** do it.
- `relationship` is not a column. It is a shortcut: `book.loans` gives you the loans, without writing the join.
- `back_populates` connects both sides. When you set `loan.book`, the loan appears in `book.loans`.

## Engine and session

| | Engine | Session |
|---|---|---|
| What it is | the way to the database, with a pool of connections | your desk: the objects you are working on |
| How many | **one** per app | **one** per request, or per job |
| Lives | as long as the app | a few milliseconds |
| May be shared | yes, by all threads | **never** between threads or requests |
| Knows your objects | no | yes |

```python
engine = create_engine(url)              # once, at the start

with Session(engine) as session:         # for every unit of work
    book = session.get(Book, 12)
    book.copies = 3
    session.commit()                     # final. Leaving the block gives the connection back
```

**Why a pool?** Opening a connection takes about 200 ms, a query on an open connection 0.3 ms. So the engine keeps
connections open and lends them out. By default it keeps 5 and opens up to 10 more. When all 15 are in use, the next
session waits for up to 30 seconds and then gives up.

```text
40 threads of FastAPI  ──►  15 connections  ──►  PostgreSQL (100 allowed)
```

That fits as long as nobody holds a connection longer than necessary. Do not do slow things that do not need the database,
like parsing a file, while a transaction is open.

## Transactions

A **transaction** is a group of changes that happens completely or not at all. The standard example is a bank transfer:
take from one account, give to the other. Half of it would be a disaster.

```text
BEGIN
  UPDATE account A  - 100
  UPDATE account B  + 100
COMMIT      both are visible to everybody, at the same moment
ROLLBACK    or none of it ever happened
```

SQLAlchemy starts the transaction by itself with the first statement. You end it, with `commit()` or `rollback()`. If you
do neither, closing the session rolls it back. **Without a message.**

**Where should commit be?** At the end of one use case, in the service. Not in the repository, because a use case may need
two repositories and one common transaction. Not in the dependency after `yield`, because then the answer is already on
its way ([the commit trap](01_FastAPI_Lessons.md#the-commit-trap)).

```text
one request = one session = one use case = one transaction = one commit
```

### Flush, commit, refresh

| Call | Sends SQL | Others can see it | Typical reason |
|---|---|---|---|
| `add(obj)` | no | no | "take care of this object" |
| `flush()` | yes | **no** | I need the new `id` before I can go on |
| `commit()` | yes (flushes first) | yes | the use case is finished |
| `rollback()` | yes | - | something went wrong, forget everything |
| `refresh(obj)` | yes, a `SELECT` | - | read the row again |

A query flushes automatically before it runs, so it sees your own changes. After `commit`, the attributes are marked as
outdated, and the next access reads them again. That is how `created_at` gets its value.

## The states of an object

```mermaid
stateDiagram-v2
    [*] --> transient: Book(...)
    transient --> pending: session.add
    pending --> persistent: flush
    persistent --> detached: session closed
    [*] --> persistent: loaded by a query
```

- **transient**: a normal Python object. The session does not know it.
- **pending**: noted, but not sent yet.
- **persistent**: has a row and an `id`. The session watches every change.
- **detached**: the session is closed. The values are still there, but nothing more can be loaded.

A session also remembers every row it has loaded, by primary key. Ask twice for book 12, and you get **the same object**
twice. This is called the *identity map*.

## Asking questions

```python
query = (
    select(Book)
    .where(Book.author == "Isaac Asimov", Book.copies > 0)      # both conditions
    .order_by(Book.title)
    .limit(20)
    .offset(40)
)
books = session.scalars(query).all()
```

`select` builds a description, `session.scalars` sends it. This is the style since SQLAlchemy 2.0. In older code you will
find `session.query(Book).filter(...)`. It still works, and new code should not use it.

Read it next to the SQL, to train both:

| SQLAlchemy | SQL |
|---|---|
| `select(Book.title)` | `SELECT title FROM book` |
| `.where(a, b)` | `WHERE a AND b` |
| `.where(or_(a, b))` | `WHERE a OR b` |
| `.where(Loan.returned_at.is_(None))` | `WHERE returned_at IS NULL` |
| `.outerjoin(Loan)` | `LEFT JOIN loan ON ...` |
| `.group_by(Book.id).having(...)` | `GROUP BY ... HAVING ...` |
| `func.count(Loan.id)` | `count(loan.id)` |

`== None` works too, but `.is_(None)` says what you mean, and the linter agrees.

## The N plus 1 problem

You load 50 books and print the borrowers of each:

```python
for book in session.scalars(select(Book)):
    print([loan.borrower for loan in book.loans])     # a hidden query, every time
```

By default, a relation is loaded when you touch it. So this is one query for the books, plus one per book:

| Way | Statements for 50 books | Time |
|---|---:|---:|
| default (lazy) | **51** | 32 ms |
| `.options(selectinload(Book.loans))` | **2** | 3 ms |

On your laptop you hardly notice. With a database in another building and 2 ms for every trip, 5,000 books take 10
seconds.

**How to find it:** switch on `create_engine(..., echo=True)` for a moment and read the log. The same query again and
again, with different numbers, is N + 1. **How to prevent it:** say in the query what you will need, or set
`relationship(lazy="raise")`, so that a forgotten one becomes an error.

## Two at the same time

Three problems, and which tool helps:

| Problem | Example | Tool |
|---|---|---|
| Both create the same thing | two uploads of one file | **unique constraint**, and answer 409 |
| Both read, calculate and write | two loans of the last copy | calculate in SQL, or lock with `with_for_update()` |
| Both want the next job | two workers | `with_for_update(skip_locked=True)`, see [11](11_Uploads_and_Jobs.ipynb) |

```mermaid
sequenceDiagram
    participant A as Ada
    participant P as PostgreSQL
    participant B as Alan
    A->>P: SELECT book 12 FOR UPDATE
    P-->>A: 1 copy, row is locked
    B->>P: SELECT book 12 FOR UPDATE
    Note over B,P: Alan waits
    A->>P: INSERT loan, COMMIT
    P-->>B: the lock is free, here is the book
    B->>P: count the loans: none left
    B->>P: ROLLBACK, the API answers 409
```

With this lock in the example project, ten simultaneous requests for the last copy gave one 201 and nine 409.

## Indexes

Without an index, PostgreSQL reads every row to find yours. An index is a sorted list with pointers, like the one at the
end of a book.

| 200,000 loans, find 10 of one reader | Time |
|---|---:|
| without index (`Seq Scan`) | 9.0 ms |
| with index (`Bitmap Index Scan`) | 0.11 ms |

- A primary key and a unique constraint have an index already. A **foreign key does not**: add `index=True`.
- An index on `(status, created_at)` helps for "status = X, oldest first". It does not help for `created_at` alone: the
  order counts, as in a telephone book that is sorted by last name, then first name.
- Every index makes writing a little slower. Create it for questions you really ask, and prove it with
  `EXPLAIN ANALYZE`.

## An analogy

The engine is the car park of a delivery company. The session is one tour with a van: you collect parcels on the way
(`add`), and at the end of the tour everything is signed for at once (`commit`). If you crash before that, all parcels go
back to the start (`rollback`). Two drivers never sit at the wheel of the same van.

Where the analogy breaks: parcels do not change by themselves in the van. Your objects can become outdated, because other
tours change the same rows at the same time.

## Real numbers

| What | Value |
|---|---|
| Open a connection | about 200 ms |
| A small query on an open connection | 0.3 ms |
| 50 books with their loans, lazy | 51 statements, 32 ms |
| The same with `selectinload` | 2 statements, 3 ms |
| Find 10 of 200,000 rows, without and with index | 9.0 ms and 0.11 ms |

*(Laptop with 8 cores, PostgreSQL 18.2 on the same computer, SQLAlchemy 2.1.10, 2026-12-31. The notebook prints your own
numbers.)*

## What can go wrong

| You see | Reason | Fix |
|---|---|---|
| Nothing is saved, and there is no error | `commit()` is missing | commit at the end of the use case |
| `PendingRollbackError` | an earlier error, and nobody rolled back | `session.rollback()` in the `except` |
| `DetachedInstanceError ... is not bound to a Session` | `book.loans` after the session was closed | load it before, with `selectinload` |
| `IntegrityError ... UniqueViolation` | the value exists already | catch it, answer 409 |
| `QueuePool limit ... reached, connection timed out` | sessions are not closed, or are kept too long | always use `with Session(...)` |
| Strange errors under load only | one session shared by several threads | one session per request |
| `Object of type int64 is not JSON serializable` | a NumPy number inside a `JSONB` column. In normal columns, psycopg 3 accepts them | `int(x)` or `float(x)` first |
| `invalid input syntax for type json` | `NaN` inside a `JSONB` column: JSON does not know it | store `None`, or leave the entry out |

## Try it

Work through [07 · SQLAlchemy examples](07_SQLAlchemy_Examples.ipynb). It shows every SQL statement as it is sent. Then
record yourself for ten minutes, without notes: *What is the difference between an engine and a session? What does a
transaction promise? How do I find an N+1?* That is most of gate F2.

## Recap

- One engine per app, one session per request, one commit per use case.
- `flush` sends, `commit` makes it final. A missing commit is silent.
- Constraints are promises of the database. They also hold when two requests come together.
- Say in the query which relations you need, or you get N + 1 queries.
- Measure before and after you add an index.

**Explain it back:** Why may all requests share one engine, but never one session?

Next: [07 · SQLAlchemy examples](07_SQLAlchemy_Examples.ipynb), then [08 · Alembic migrations](08_Alembic_Migrations.md)
