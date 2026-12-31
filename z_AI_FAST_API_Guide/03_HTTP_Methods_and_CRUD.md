# 03 · HTTP methods and CRUD

> Prerequisites: [01 · FastAPI lessons](01_FastAPI_Lessons.md) and [02 · Pydantic explained](02_Pydantic_Explained.ipynb).

**The question:** Which HTTP method do I use for what, and which status code do I answer with?

**The short answer:** The path names a thing, the method says what to do with it, and the status code says how it went.
`POST` creates, `GET` reads, `PUT` replaces, `PATCH` changes a part, `DELETE` removes.

## Index

- [The picture](#the-picture)
- [Paths name things](#paths-name-things)
- [The five methods](#the-five-methods)
- [Status codes](#status-codes)
- [Lists: filter, sort, page](#lists-filter-sort-page)
- [Slow work: 202 and a job](#slow-work-202-and-a-job)
- [One shape for all errors](#one-shape-for-all-errors)
- [An analogy](#an-analogy)
- [Real numbers](#real-numbers)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart TD
    Q{"What does the client want?"} -->|"read"| G["GET<br/>200"]
    Q -->|"create, the server chooses the id"| P["POST<br/>201 + Location"]
    Q -->|"replace all of it"| U["PUT<br/>200"]
    Q -->|"change some fields"| A["PATCH<br/>200"]
    Q -->|"remove"| D["DELETE<br/>204"]
    Q -->|"start something slow"| J["POST to a job list<br/>202 + Location"]
```

Text version: read → `GET`, create → `POST`, replace → `PUT`, change a part → `PATCH`, remove → `DELETE`, start slow
work → `POST`, answered with 202.

CRUD = **C**reate, **R**ead, **U**pdate, **D**elete: the four things almost every program does with stored data.

## Paths name things

A path is a noun, never a verb. The method is the verb.

| Good | Not good | Why |
|---|---|---|
| `GET /v1/books/12` | `GET /v1/getBook?id=12` | the method already says "get" |
| `POST /v1/books` | `POST /v1/books/create` | `POST` already says "create" |
| `GET /v1/books/12/loans` | `GET /v1/loansOfBook/12` | from general to special, readable from left to right |

- Use the plural, and use it everywhere: `/books` is the list, `/books/12` is one element of it.
- One level of nesting is enough. A loan has its own id, so `/loans/7` is better than `/books/12/loans/7/fee`.
- Sometimes there is an action that is not create, read, update or delete. Then a verb at the end is fine:
  `POST /v1/loans/7/return`.

## The five methods

Two words you need for the table:

- **Safe:** the request changes nothing. A browser may repeat or preload it.
- **Idempotent:** sending it twice has the same effect as sending it once. A client that got no answer may simply try
  again.

| Method | Meaning | Body | Safe | Idempotent | Success |
|---|---|---|---|---|---|
| `GET` | read | no | yes | yes | 200 |
| `POST` | create, or start something | yes | no | **no** | 201 or 202 |
| `PUT` | replace completely | yes, everything | no | yes | 200 |
| `PATCH` | change a part | yes, only the changes | no | usually | 200 |
| `DELETE` | remove | no | no | yes | 204 |

Why idempotent matters: a phone loses the network right after sending. Did the request arrive? With `PUT` and `DELETE`,
the phone just sends it again. With `POST`, there might be two books afterwards. That is why the example project refuses
a second book with the same ISBN: the repeated `POST` gets a 409 instead of creating a duplicate.

### GET

```http
GET /v1/books/12 HTTP/1.1
X-API-Key: ...
```

- Never change anything in a `GET`. Search engines and browsers call links on their own.
- One thing: 200, or **404** when it does not exist.
- A list: always 200. An empty list is a good answer, not an error.

### POST

```http
POST /v1/books HTTP/1.1
Content-Type: application/json

{"isbn": "9780441013593", "title": "Dune", "author": "Frank Herbert", "year": 1965}
```

```http
HTTP/1.1 201 Created
Location: /v1/books/12

{"id": 12, "isbn": "9780441013593", "title": "Dune", ...}
```

- **201** and the finished object, so that the client learns the `id`.
- The `Location` header says where the new thing lives.
- **409 Conflict** when it clashes with something that exists.
- **422** when the data itself is wrong.

### PUT and PATCH

Both change an existing thing. The difference is what happens to the fields you do **not** send:

```text
stored:          {"title": "Dune", "year": 1965, "copies": 2}

PUT   {"title": "Dune", "year": 1966}      →  {"title": "Dune", "year": 1966, "copies": 1}
                                               copies was not sent: back to its default

PATCH {"year": 1966}                       →  {"title": "Dune", "year": 1966, "copies": 2}
                                               copies was not sent: left alone
```

Most APIs only offer `PATCH`. It is what a form with a Save button needs, and two people who change different fields do
not overwrite each other. How to find out what was sent is explained in
[02 · Pydantic explained](02_Pydantic_Explained.ipynb#the-patch-problem).

### DELETE

- **204 No Content** and an empty body.
- Deleting it again: **404**, because it is not there any more. The method is still idempotent: the effect on the server
  is the same after one call and after two. Only the answer differs.
- If other data depends on it, refuse with **409** instead of deleting more than the client expects.

## Status codes

The first digit is the most important part: **2xx** worked, **3xx** look elsewhere, **4xx** you made a mistake, **5xx** I
made a mistake.

| Code | Name | Use it when |
|---|---|---|
| 200 | OK | read or changed |
| 201 | Created | something new exists |
| 202 | Accepted | the work was accepted, but is not done yet |
| 204 | No Content | done, and there is nothing to say |
| 400 | Bad Request | the request makes no sense, and no other code fits better |
| 401 | Unauthorized | I do not know who you are: key or token missing or wrong |
| 403 | Forbidden | I know who you are, and you may not do this |
| 404 | Not Found | there is no such thing |
| 405 | Method Not Allowed | the path exists, the method does not |
| 409 | Conflict | valid request, but it clashes with the current state |
| 413 | Content Too Large | the body is too big |
| 422 | Unprocessable Content | the data does not fit the model. FastAPI answers this for you |
| 500 | Internal Server Error | a bug. Never send it on purpose |
| 503 | Service Unavailable | not now, for example the database is down |

Write `status.HTTP_409_CONFLICT` instead of `409` if you like names better than numbers. The program does the same.

```mermaid
flowchart TD
    A{"Is the key right?"} -->|"no"| R401["401"]
    A -->|"yes"| B{"Does the data fit the model?"}
    B -->|"no"| R422["422"]
    B -->|"yes"| C{"Does the thing exist?"}
    C -->|"no"| R404["404"]
    C -->|"yes"| D{"Does it clash with something?"}
    D -->|"yes"| R409["409"]
    D -->|"no"| OK["2xx"]
```

## Lists: filter, sort, page

Never return "all". One day, all will be a million rows.

```http
GET /v1/books?author=Asimov&limit=20&offset=40
```

```json
{"items": [ ... ], "total": 57, "limit": 20, "offset": 40}
```

- `limit` = how many, with an upper bound (`le=100`). `offset` = how many to skip.
- `total` lets the client calculate the number of pages.
- **Always sort**, by something unique. Without an order the database may return rows in any order, and page 2 can repeat
  rows of page 1.
- An object around the list (`{"items": ...}`) can grow later. A bare list cannot.

```text
 rows sorted by id:  1 2 3 4 5 │ 6 7 8 9 10 │ 11 12
                     offset=0  │ offset=5   │ offset=10
                     limit=5   │ limit=5    │ limit=5  → only 2 rows: the last page
```

`offset` gets slow when it is very large, because the database has to count through all skipped rows. For big tables
people use "everything after id 1000" instead (**keyset pagination**). Know the word; you do not need it yet.

## Slow work: 202 and a job

If something takes longer than a second or two, do not let the client wait. Accept the work, and give it an address where
the client can ask how it is going:

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant W as Worker
    C->>A: POST /v1/reports
    A-->>C: 202 Accepted, Location: /v1/jobs/5
    A->>W: job 5 is waiting
    C->>A: GET /v1/jobs/5
    A-->>C: 200 {"status": "running"}
    W->>A: job 5 is finished
    C->>A: GET /v1/jobs/5
    A-->>C: 200 {"status": "succeeded"}
```

A failed job is still **200** when the client asks for the job: the question "how is job 5?" was answered. The failure is
in the content: `{"status": "failed", "error": "..."}`. More in
[11 · Uploads and jobs](11_Uploads_and_Jobs.ipynb).

## One shape for all errors

Decide once what an error looks like, then use it everywhere:

```json
{"error": {"code": "isbn_exists", "message": "A book with ISBN 9780441013593 already exists"}}
```

- `code` is for programs. It never changes, so a client can write `if code == "isbn_exists"`.
- `message` is for people. You may improve the wording at any time.
- Do not send stack traces or SQL to the client. They belong in the log.

## An analogy

A form in an office. The path is the name of the file, the method is the box you tick: read, new, replace, correct,
destroy. The status code is the stamp that comes back.

Where the analogy breaks: an office clerk notices when you hand in the same form twice by mistake. An API only notices if
you build that in.

## Real numbers

These are real answers of the example API (31 December 2026):

| Request | Answer |
|---|---|
| Ten clients create the same ISBN at the same moment | one 201, nine 409 |
| Ten clients borrow the last copy at the same moment | one 201, nine 409 |
| `GET /v1/books/99999999999999` | 422, because the number is larger than PostgreSQL's `integer` |
| `PUT /v1/books` | 405, with `Allow: GET, HEAD`. `POST` works too, but the framework only names the first route it finds |

## What can go wrong

| Mistake | What happens | Better |
|---|---|---|
| 200 with `{"error": ...}` in the body | clients believe that it worked | use the right 4xx code |
| 500 for a duplicate | your log is full of false alarms | catch the conflict, answer 409 |
| 404 for an empty list | the client thinks the address is wrong | 200 with `[]` |
| 401 and 403 mixed up | the client asks for a new login, which cannot help | 401 = who are you? 403 = you may not |
| `PATCH` that sets missing fields to `null` | data is lost without a message | [the PATCH problem](02_Pydantic_Explained.ipynb#the-patch-problem) |
| A `GET` that changes something | a preview or a crawler triggers it | use `POST` |

## Try it

Build all of this step by step in [03 · CRUD examples](03_CRUD_Examples.ipynb). Then close it, and write a CRUD API for
something else from memory: plants, films, bicycles. That is exactly what gate **F1** asks for.

## Recap

- Nouns in the path, the verb is the method.
- 2xx worked, 4xx the client's mistake, 5xx your mistake.
- `POST` is not idempotent: protect yourself against duplicates with a unique value and 409.
- `PATCH` changes only what was sent. `PUT` replaces everything.
- Lists always have a limit and an order.

**Explain it back:** A client sends the same `DELETE` twice and gets 204, then 404. Why do we still call `DELETE`
idempotent?

Next: [03 · CRUD examples](03_CRUD_Examples.ipynb), then [04 · Project structure](04_Project_Structure.md)
