# 14 · Bruno: click on your API inside VS Code

> Prerequisites: a running API. The steps below use the [example project](example_bookshelf/README.md).

**The question:** How do I send requests to my API by hand, save them, and run them all with one click?

**The short answer:** Bruno stores each request as a small text file in your repository. You edit and send them inside VS
Code, share them through Git, and run the whole collection as a test, on your computer or in CI.

## Index

- [The picture](#the-picture)
- [Bruno, Swagger or pytest](#bruno-swagger-or-pytest)
- [Set it up](#set-it-up)
- [What is in the folder](#what-is-in-the-folder)
- [The five methods](#the-five-methods)
- [Assertions and tests](#assertions-and-tests)
- [Send a file](#send-a-file)
- [Run everything](#run-everything)
- [Start from your own API](#start-from-your-own-api)
- [An analogy](#an-analogy)
- [Real numbers](#real-numbers)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart LR
    F["bruno/ folder<br/>.yml files in Git"] --> V["Bruno in VS Code<br/>click Send"]
    F --> C["bru run<br/>on the command line"]
    E["environment: address and key"] --> V
    E --> C
    V -->|"HTTP"| A["Your API"]
    C -->|"HTTP"| A
```

Text version: the requests are files. VS Code and the command line read the same files. Address and key come from an
environment, so the same request works for your laptop and for a server.

## Bruno, Swagger or pytest

You have three ways to call your API. Each has its place:

| | `/docs` | Bruno | pytest |
|---|---|---|---|
| Good for | a quick look | trying things while you build, showing them to others | proving that it works |
| Remembers requests | no | yes, in Git | yes, in Git |
| Needs a running server | yes | yes | no |
| Several steps in a row | by hand | yes | yes |
| Runs in CI | no | yes | yes |

Bruno does not replace pytest. pytest has its own database and starts clean every time. Bruno talks to the real running
server, with everything in between.

## Set it up

1. Install the extension **Bruno** (`bruno-api-client.bruno`) in VS Code. A Bruno icon appears in the bar on the left.
2. Start the example API in a terminal:

```powershell
cd z_AI_FAST_API_Guide\example_bookshelf
uv run fastapi dev
```

3. Give Bruno the key. Copy the example file and enter the same `API_KEY` as in the `.env` of the app:

```powershell
Copy-Item bruno\.env.sample bruno\.env
```

4. Click the Bruno icon, choose **Open Collection**, and select the folder `example_bookshelf\bruno`.
5. At the top right, change **No Environment** to **local**.
6. Open **Books → Create a book** and press **Send**. You should see `201 Created`.

If you open a `.yml` file in the normal file explorer, you see the text. The Bruno icon at the top right of the editor
switches to the form view, and back.

> **Which format?** Older tutorials show files that end in `.bru`. This format is deprecated and will be supported until
> January 2028. The current format is YAML (`.yml`), with `opencollection.yml` as the main file. This guide uses YAML
> only.

## What is in the folder

```text
bruno/
├── opencollection.yml        name of the collection, and the key for all requests
├── .env.sample               copy it to .env and enter your key
├── .env                      your key, not in Git
├── environments/
│   └── local.yml             address and key for your computer
├── health/
│   ├── folder.yml
│   └── ready.yml
└── books/
    ├── folder.yml
    ├── create.yml
    ├── create-duplicate.yml
    └── ...
```

The key is entered **once**, for the whole collection:

```yaml
opencollection: 1.0.0
info:
  name: Bookshelf API
# Every request inherits this key, unless it says something else.
request:
  auth:
    type: apikey
    key: X-API-Key
    value: "{{apiKey}}"
    placement: header
bundled: false
```

And the environment says what the names mean:

```yaml
name: local
variables:
  - name: baseUrl
    value: http://127.0.0.1:8000
  - name: apiKey
    value: "{{process.env.API_KEY}}"
```

- `{{baseUrl}}` in a request is replaced by the value of the environment. For a server, you add `environments/server.yml`
  with another address, and the requests stay the same.
- `process.env.API_KEY` comes from the file `bruno/.env`. So the key is never in Git.

## The five methods

### POST create

```yaml
info:
  name: Create a book
  type: http
  seq: 1
  tags:
    - smoke

http:
  method: POST
  url: "{{baseUrl}}/v1/books"
  body:
    type: json
    data: |-
      {
        "isbn": "{{isbn}}",
        "title": "Dune",
        "author": "Frank Herbert",
        "year": 1965
      }
  auth: inherit

runtime:
  scripts:
    - type: before-request
      code: |-
        // A new 13-digit ISBN each time, so the request can be sent again and again.
        bru.setVar("isbn", String(Date.now()).padStart(13, "0"));
    - type: after-response
      code: |-
        // Remember the id for the requests that follow.
        bru.setVar("bookId", res.body.id);
  assertions:
    - expression: res.status
      operator: eq
      value: "201"
    - expression: res.body.copies
      operator: eq
      value: "1"
    - expression: res.headers.location
      operator: contains
      value: "/v1/books/"
```

| Part | Meaning |
|---|---|
| `seq` | the position when everything runs |
| `tags` | for running only some of them |
| `body` | the JSON. `{{isbn}}` is a variable |
| `auth: inherit` | take the key from the collection. **If this line is missing, no key is sent** |
| `before-request` | JavaScript that runs before sending |
| `after-response` | JavaScript that runs afterwards. Here it remembers the `id` |
| `assertions` | what must be true |

### GET read

```yaml
info:
  name: Get the book
  type: http
  seq: 4
  tags:
    - smoke

http:
  method: GET
  url: "{{baseUrl}}/v1/books/:book_id"
  params:
    - name: book_id
      value: "{{bookId}}"
      type: path
  auth: inherit

runtime:
  assertions:
    - expression: res.status
      operator: eq
      value: "200"
    - expression: res.body.title
      operator: eq
      value: "Dune"
```

`:book_id` in the address is a **path** parameter. Its value is `{{bookId}}`, which the first request has remembered. This
is called **chaining**: the answer of one request is used in the next one.

### PATCH change

```yaml
info:
  name: Change the number of copies
  type: http
  seq: 6

http:
  method: PATCH
  url: "{{baseUrl}}/v1/books/:book_id"
  params:
    - name: book_id
      value: "{{bookId}}"
      type: path
  body:
    type: json
    data: |-
      {
        "copies": 2
      }
  auth: inherit

runtime:
  assertions:
    - expression: res.status
      operator: eq
      value: "200"
    - expression: res.body.copies
      operator: eq
      value: "2"
    - expression: res.body.title
      operator: eq
      value: "Dune"
```

Two checks: `copies` has changed, and `title` has **not**. That is the point of `PATCH`.

### DELETE remove

```yaml
info:
  name: Delete the book
  type: http
  seq: 7

http:
  method: DELETE
  url: "{{baseUrl}}/v1/books/:book_id"
  params:
    - name: book_id
      value: "{{bookId}}"
      type: path
  auth: inherit

runtime:
  assertions:
    - expression: res.status
      operator: eq
      value: "204"
```

### And the unhappy cases

`create-duplicate.yml` expects 409, `create-invalid.yml` 422, `get-deleted.yml` 404 and `without-key.yml` 401. Save such
requests as well. When somebody asks "what happens if...?", you click instead of explaining.

## Assertions and tests

**Assertions** are lines without code: a value, a comparison, an expectation.

| Expression | Operator | Value |
|---|---|---|
| `res.status` | `eq` | `200` |
| `res.body.items[0].title` | `eq` | `Dune` |
| `res.body.items` | `isNotEmpty` | |
| `res.headers['content-type']` | `contains` | `json` |
| `res.responseTime` | `lt` | `500` |

More operators: `neq`, `gt`, `gte`, `lte`, `isNumber`, `isString`, `isNull`, `startsWith`, `matches`, `length`.

For everything else there are **tests**, in JavaScript:

```yaml
info:
  name: Create with bad data (422)
  type: http
  seq: 3

http:
  method: POST
  url: "{{baseUrl}}/v1/books"
  body:
    type: json
    data: |-
      {
        "isbn": "123",
        "title": "",
        "author": "Frank Herbert",
        "year": "soon"
      }
  auth: inherit

runtime:
  scripts:
    - type: tests
      code: |-
        test("every wrong field is named", function () {
          expect(res.body.error.fields).to.have.all.keys("body.isbn", "body.title", "body.year");
        });
  assertions:
    - expression: res.status
      operator: eq
      value: "422"
```

`expect(...).to...` reads like a sentence. In scripts, `res` is the answer, and `bru.setVar("name", value)` remembers
something for later requests.

## Send a file

For your upload endpoint, choose the body type **Multipart Form**, and add a field of the type *file*. In the file it
looks like this:

```yaml
http:
  method: POST
  url: "{{baseUrl}}/covers"
  body:
    type: multipart-form
    data:
      - name: file            # must be the name of the parameter in your endpoint
        type: file
        value:
          - files/dune.png    # relative to the folder of the collection
  auth: inherit
```

Do not set `Content-Type` yourself. Bruno has to add the separator between the parts.

## Run everything

In VS Code: right-click the collection or a folder, then **Run**.

On the command line, you need the Bruno CLI. It is a Node.js program:

```powershell
npm install -g @usebruno/cli            # -g = for all projects on this computer
cd z_AI_FAST_API_Guide\example_bookshelf\bruno
bru run --env local
```

```text
health\ready (200 OK) - 211 ms
Assertions
   ✓ res.status: eq 200
   ✓ res.body.status: eq ready
books\create (201 Created) - 34 ms
Assertions
   ✓ res.status: eq 201
   ✓ res.body.copies: eq 1
   ✓ res.headers.location: contains /v1/books/
books\create-duplicate (409 Conflict) - 7 ms
Assertions
   ✓ res.status: eq 409
   ✓ res.body.error.code: eq isbn_exists
books\create-invalid (422 Unprocessable Entity) - 5 ms
Tests
   ✓ every wrong field is named
Assertions
   ✓ res.status: eq 422
books\get (200 OK) - 8 ms
Assertions
   ✓ res.status: eq 200
   ✓ res.body.title: eq Dune
books\list (200 OK) - 10 ms
Assertions
   ✓ res.status: eq 200
   ✓ res.body.items: isNotEmpty
   ✓ res.body.limit: eq 5
books\patch (200 OK) - 11 ms
Assertions
   ✓ res.status: eq 200
   ✓ res.body.copies: eq 2
   ✓ res.body.title: eq Dune
books\delete (204 No Content) - 8 ms
Assertions
   ✓ res.status: eq 204
books\get-deleted (404 Not Found) - 7 ms
Assertions
   ✓ res.status: eq 404
   ✓ res.body.error.code: eq book_not_found
books\without-key (401 Unauthorized) - 3 ms
Assertions
   ✓ res.status: eq 401

📊 Execution Summary
┌───────────────┬────────────────┐
│ Metric        │     Result     │
├───────────────┼────────────────┤
│ Status        │     ✓ PASS     │
├───────────────┼────────────────┤
│ Requests      │ 10 (10 Passed) │
├───────────────┼────────────────┤
│ Tests         │      1/1       │
├───────────────┼────────────────┤
│ Assertions    │     20/20      │
├───────────────┼────────────────┤
│ Duration (ms) │      1003      │
└───────────────┴────────────────┘
```

| Flag | Meaning |
|---|---|
| `--env local` | which environment |
| `bru run books` | only one folder |
| `--tags=smoke` | only requests with this tag |
| `--bail` | stop at the first failure |
| `--env-var apiKey=...` | set one variable for this run only. For CI, where there is no `.env` |
| `--reporter-html report.html` | write a report that you can open in the browser |
| `--iteration-count 5` | run everything five times |

When something fails, `bru` ends with exit code 1. That is how a CI system knows that it has to stop.

Use Bruno as your remote control while you build. Do not build your quality on it: that is what pytest is for.

## Start from your own API

You do not have to type every request. FastAPI describes your API in `openapi.json`, and Bruno can read that. In VS Code:
the **+** button, then **Import Collection**. Or on the command line, while the API is running:

```powershell
bru import openapi --source http://127.0.0.1:8000/openapi.json --output bruno --collection-name "FLAME-Tool"
```

`--source` = where the description is, `--output` = where to put the result. A new folder with the name of the collection
appears there. You get one file per endpoint, in folders named after your `tags`, with the key already filled in. The bodies are empty, and there are no assertions yet. That part
stays with you.

## An analogy

A remote control with programmable buttons. Each button is one request. You can press them one by one, or press "play all"
and watch whether every lamp turns green.

Where the analogy breaks: a remote control always works in the same way. These requests change real data in your
development database, so the second run starts with what the first one left behind.

## Real numbers

| What | Value |
|---|---|
| The collection of the example | 10 requests, 20 assertions, 1 test |
| One complete run | about 1 s |
| A run with a wrong key | stops at the first request, exit code 1 |

*(Bruno CLI 4.4.0, 2026-12-31. The clicks in VS Code were written from the official documentation of the extension 6.1.
The files themselves were run with the command line.)*

## What can go wrong

| You see | Reason | Fix |
|---|---|---|
| 401 for every request | no environment selected, no `bruno/.env`, or another key than in the app | step 3 and 5 above |
| 401 for one request only | `auth: inherit` is missing | add it |
| `{{baseUrl}}` appears in the address | no environment selected | choose **local** |
| `connect ECONNREFUSED` | the API is not running, or on another port | look into the terminal |
| 422 for a request with a file | the field is not called like the parameter | `name: file` |
| The key is cut off | it contains `#`. In Bruno's `.env`, everything after `#` is a comment | put the value in quotes |
| 409 when you send "create" again | the ISBN exists already. That is correct behaviour | new values in a `before-request` script |

## Try it

1. Send all requests of the folder **Books** from top to bottom, one by one. Before each click, say which status code you
   expect.
2. Add a request **Borrow the book**: `POST /v1/books/:book_id/loans` with `{"borrower": "Ada"}`. Then try to delete the
   book. Which code do you expect now?
3. Break one assertion on purpose and run the collection. Where do you see the reason?

## Recap

- One request = one `.yml` file in Git. Addresses and keys come from the environment.
- `auth: inherit`, or no key is sent.
- Chain requests with `bru.setVar` and `{{name}}`.
- `bru run` turns the collection into a test for the running system.

**Explain it back:** Why does the collection contain requests that are supposed to fail?

Next: [15 · Docker and CI](15_Docker_and_CI.md)
