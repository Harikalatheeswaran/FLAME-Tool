# 17 · From lessons to FLAME-Tool: what you know, and where you need it

> Prerequisites: the lessons that the table below names for your current package. Not all of them.

**The question:** I understand the library example. How do I get from there to my own project?

**The short answer:** Every idea of the library has a twin in FLAME-Tool. This page names the twins, explains how each
endpoint should behave, and lists the decisions that are yours. It contains **no solutions**: the core code is your work,
because in an interview you will have to explain every line of it.

## Index

- [The picture](#the-picture)
- [The twins](#the-twins)
- [Which lesson for which package](#which-lesson-for-which-package)
- [The data model](#the-data-model)
- [How the endpoints should behave](#how-the-endpoints-should-behave)
- [Rules are pure functions](#rules-are-pure-functions)
- [Decisions you will be asked about](#decisions-you-will-be-asked-about)
- [What stays out](#what-stays-out)
- [An analogy](#an-analogy)
- [Recap](#recap)

## The picture

```mermaid
flowchart TB
    C["Client: Bruno, pytest, /docs<br/>lessons 13, 14"] -->|"POST /v1/files + key<br/>lessons 03, 12"| A["FastAPI app<br/>lessons 01, 02, 09"]
    A -->|"sha256, store the file<br/>lesson 11"| V["folder data/<br/>lesson 10"]
    A -->|"facts and jobs"| DB[("PostgreSQL<br/>lessons 06, 07, 08")]
    W["Worker, from P5 on<br/>lesson 11"] -->|"FOR UPDATE SKIP LOCKED"| DB
    W -->|"reads"| V
    W --> P["mf4: parser<br/>lesson 10"]
    P --> R["rules: threshold, stuck,<br/>dropout, rate of change"]
    R -->|"summaries and events"| DB
```

Text version: the client sends a file. The API stores it in a folder and writes the facts into the database. A job is
created. The parser reads the file, the rules look for failures, and the results go into the database. The client asks for
them.

## The twins

| In the library | In FLAME-Tool | What is the same |
|---|---|---|
| `Book` with a unique `isbn` | `source_file` with a unique `sha256` | the database refuses duplicates, the API answers 409 |
| `Loan` belongs to a `Book` | `ingestion_job` belongs to a `source_file` | foreign key, and an index on it |
| `returned_at` is empty or not | `status`: queued, running, succeeded, failed | the state is in a column |
| `late_fee(due_on, returned_on)` | a rule: `timestamps, samples, params → events` | a pure function, testable without anything |
| `FlatFee`, `DailyFee` with `kind` ([02](02_Pydantic_Explained.ipynb#when-one-field-decides-the-rest)) | the `params` of a rule, depending on its `kind` | discriminated union, stored as `JSONB` |
| `FeePolicy` with several classes ([00](00_The_Basics.ipynb#7-abstract-classes-a-promise)) | four kinds of rules | one question, several interchangeable answers |
| `write_roast` returns the truth ([10](10_MF4_Files.ipynb#write-a-file)) | your generator | the test knows the right answer |
| Upload of a cover ([11](11_Uploads_and_Jobs.ipynb#copy-it-in-small-pieces)) | upload of an MF4 file | pieces, fingerprint, rename |
| Couriers and parcels ([11](11_Uploads_and_Jobs.ipynb#two-workers-one-waiting-line)) | workers and jobs | `SKIP LOCKED` |
| `GET /v1/books?author=&limit=&offset=` | `GET /v1/files/{id}/failures?severity=&channel=&limit=&offset=` | filter, page, fixed order |

When you are stuck, open the twin and ask: *what is this line there for?* Then close it and write your own.

## Which lesson for which package

Read **just in time**: one lesson, then use it the same week.

| Package | Read before | You type it yourself | A draft is allowed, but explain every line |
|---|---|---|---|
| **P0** Repo and tools | [04](04_Project_Structure.md), first half of [13](13_Testing_with_pytest.md) | one test, `docs/synthetic-data.md` | `pyproject.toml`, `.gitignore`, README |
| **P1** Generator, parser | [00](00_The_Basics.ipynb) (5 to 8), [10](10_MF4_Files.ipynb), [13](13_Testing_with_pytest.md) | generator, parser, tests | |
| **P2** Database | [05](05_Settings_and_Secrets.md), [06](06_PostgreSQL_Setup.md), [07](07_SQLAlchemy_Explained.md), [08](08_Alembic_Migrations.md) | models, repository functions, one integration test | `compose.yaml`, `env.py` |
| **P3** Rules, CI | [00](00_The_Basics.ipynb#7-abstract-classes-a-promise), [02](02_Pydantic_Explained.ipynb), first half of [15](15_Docker_and_CI.md) | the four rules and their tests | the workflow file |
| **P4** API = MVP | [01](01_FastAPI_Lessons.md), [03](03_HTTP_Methods_and_CRUD.md), [09](09_FastAPI_with_PostgreSQL.md), [11](11_Uploads_and_Jobs.ipynb), [12](12_Authentication_Explained.md), [14](14_Bruno_API_Client.md) | endpoints, services, schemas, tests | README text |
| **P5** Worker | second half of [11](11_Uploads_and_Jobs.ipynb) | the worker, and the test with two workers | |
| **P6** Docker | [15](15_Docker_and_CI.md) | | `Dockerfile`, compose file |
| **P7** Logs, indexes | [07](07_SQLAlchemy_Explained.md#indexes), [16](16_Debugging_and_Troubleshooting.md#logging-instead-of-print) | middleware, measurements | |
| **P8** README, demo | | the text about your decisions | formatting |

## The data model

```mermaid
erDiagram
    source_file ||--o{ ingestion_job : "is processed by"
    source_file ||--o{ channel_summary : "has one per channel"
    source_file ||--o{ failure_event : "contains"
    rule ||--o{ failure_event : "found by"
    source_file {
        int id PK
        text filename "only for showing"
        text sha256 UK
        bigint size_bytes
        timestamptz uploaded_at
    }
    ingestion_job {
        int id PK
        int file_id FK
        text status "queued running succeeded failed"
        int attempts
        text last_error
        timestamptz locked_at
        timestamptz created_at
    }
    channel_summary {
        int id PK
        int file_id FK
        text channel
        bigint samples
        float min
        float max
        float mean
        float start_s
        float end_s
        int gap_count
    }
    rule {
        int id PK
        text name
        text kind
        jsonb params
        text severity
        bool enabled
    }
    failure_event {
        int id PK
        int file_id FK
        int rule_id FK
        text channel
        text severity
        float start_s
        float end_s
        jsonb details
    }
```

Text version: five tables, taken from your plan. One file has many jobs, many summaries and many failure events. Every
event knows the rule that found it.

**Questions to answer before you write `models.py`.** There is not one right answer. But you must have one, with a reason:

1. `channel_summary`: may the same channel appear twice for one file? If not, which constraint says so?
2. `status`: a text with a `CHECK`, or a PostgreSQL enum? Think of [08](08_Alembic_Migrations.md#what-autogenerate-does-not-see).
3. An empty channel has no minimum. May `min` be empty, or is there no row at all?
4. What happens to the events when a file is deleted? And what happens to them when a **rule** is deleted?
5. `failure_event.severity` is also in `rule`. Why store it twice? *(What should an old event say after somebody has
   changed the rule?)*
6. Two channels in different groups can have the same name. Do you want to know which group it was?

**Indexes** from your plan, and the question each of them answers:

| Index | Question |
|---|---|
| `ingestion_job (status, created_at)` | which is the oldest waiting job? |
| `failure_event (file_id, severity)` | all critical events of this file |
| `failure_event (channel)` | all events of this channel, in all files |

## How the endpoints should behave

All below `/v1` need the key, so a **401** is possible everywhere. Write down the answers for each endpoint **before** you
write its code. Then turn each line into a test.

### POST files

```mermaid
flowchart TD
    A["file arrives"] --> B{"too large?"}
    B -->|"yes"| E1["413"]
    B -->|"no"| C{"starts with 'MDF     '?"}
    C -->|"no"| E2["your decision: 415 or 422"]
    C -->|"yes"| D["copy to a temporary name, count, hash"]
    D --> F["rename to the fingerprint"]
    F --> G["INSERT, commit"]
    G -->|"sha256 is new"| OK["201 + Location + facts"]
    G -->|"unique violation"| E3["409 + id of the existing file"]
```

- The answer contains facts about the file, not its place on the disk.
- For the 409, you need the id of the **other** file. After the `rollback`, one short query finds it.
- Does this endpoint also read the content? No. It accepts. Processing is the task of the job.

### POST files id jobs, and GET jobs id

| Situation | Answer |
|---|---|
| The file does not exist | 404 |
| A new job | **202**, `Location: /v1/jobs/{id}` |
| The file is damaged | still 202 for the creation. The **job** ends as `failed`, with a `last_error` that a person understands |
| `GET /v1/jobs/{id}` for a failed job | **200** with `"status": "failed"`. Asking worked, only the job did not |
| There is already a job that is queued or running | your decision: a second one, or 409? |

In P4 the endpoint does the work itself, before it answers. In P5 a worker does it. If you put the work into one
function, `process_job(session, job_id)`, then P5 only changes **who calls it**.

```text
P4:  endpoint ──► create job ──► process_job ──► 202 (already finished)
P5:  endpoint ──► create job ──────────────────► 202 (queued)
     worker   ──► take the next job ──► process_job
```

### GET files id summary and failures

- An unknown file is a **404**. A known file without failures is a **200** with an empty list. For the client, these are
  two very different messages.
- What if the file has not been processed yet? An empty list would be a lie: "no failures found", although nobody has
  looked. Decide how the client learns the difference.
- `severity` is one of a few words. Use an enum, and a typing mistake becomes a 422 instead of an empty list.
- Always sort: by `start_s`, and by `id` when two events start at the same moment.

### GET and POST rules

- `params` depend on `kind`. A threshold needs a limit. A stuck value needs a duration. Check it at the door
  ([02](02_Pydantic_Explained.ipynb#when-one-field-decides-the-rest)), and a wrong rule can never reach the engine.
- Rules are data, not code. A new limit does not need a new version of your program.

### GET health and ready

Without a key, as in the [example](09_FastAPI_with_PostgreSQL.md#alive-or-ready).

## Rules are pure functions

This is the part that nobody else in the interview queue has. Keep it clean:

```text
timestamps ─┐
samples    ─┼──►  a rule  ──►  a list of findings (start, end, details)
parameters ─┘

no file · no database · no HTTP · no clock · no random numbers
```

| Rule | Look at | Questions for you |
|---|---|---|
| Threshold | the value | Is one sample too high already an event, or only after some time? Are 100 samples in a row 1 event or 100? |
| Stuck value | how long nothing changes | Exactly equal, or almost? A parked car has a speed of 0 for hours. Is that an error? |
| Dropout | the distance between time stamps | Compared with which normal distance? Who knows it: the rule, or the data? |
| Rate of change | difference divided by time | What about a hole in between? And the `uint8` trap from [10](10_MF4_Files.ipynb#channels-that-make-trouble)? |

"100 samples in a row are one event" is the most interesting programming task in P3. Draw it on paper first:

```text
too high?   0 0 1 1 1 1 0 0 0 1 1 0
                └─ event 1 ┘   └─ 2 ┘
```

`np.diff` on this row of zeros and ones shows you where an event begins and where it ends.

For every rule, write at least these tests: a clear hit, a clean signal without a hit, exactly at the limit, an empty array,
and one array with NaN.

## Decisions you will be asked about

Write one line for each into your README, while you still know the reason:

1. Why PostgreSQL as a queue, and not Redis?
2. Why are the files on the disk, and not in the database?
3. Why `def` endpoints, and not `async def`?
4. Why a static API key, and not JWT?
5. Why synchronous processing first, and a worker later?
6. What happens when the worker dies in the middle of a job?
7. How do you make sure that a second run does not store everything twice?
8. Why synthetic data, and how do you know that your parser is right?
9. What would you change for 100 times the load?

A reviewer does not expect perfect answers. They look for somebody who had a reason.

## What stays out

From your plan: no Redis, Kafka, Airflow, Kubernetes, Terraform, no frontend, no JWT, no object storage. Each of them is a
good topic for a conversation, and none of them brings the MVP closer.

And always: **only synthetic data, only generic signal names.** Nothing from a real vehicle, a real log or a company
belongs into this repository, not even as an example in a comment.

## An analogy

You have learned to drive in a small car. Now you get your own, and it is a van. Steering wheel, brake and mirrors are the
same. You still have to drive it yourself, and nobody passes the test by watching.

Where the analogy breaks: with a van, a mistake is expensive. Here, `git restore` is free. So try things.

## Recap

- Find the twin, understand it, close it, write your own.
- Read a lesson just before you need it.
- Write down the answers of an endpoint before its code.
- Rules know arrays, nothing else.
- Every decision needs one sentence with "because".

**Explain it back:** A client asks for the failures of a file that was uploaded a second ago and not processed yet. What
should your API answer, and why?

Next: [18 · Cheat sheet](18_Cheat_Sheet.md)
