# 12 · Authentication explained: who are you, and what may you do

> Prerequisites: [01 · FastAPI lessons](01_FastAPI_Lessons.md) (dependencies),
> [05 · Settings and secrets](05_Settings_and_Secrets.md).

**The question:** How does an API know who is calling, without asking for the password every time?

**The short answer:** The client sends proof with every request. For programs, that is an **API key**: a long secret. For
people, it is usually a **token** that they get after logging in. A JWT is a token that is signed, so that nobody can
change it.

> **For FLAME-Tool:** your plan uses one API key and explicitly leaves JWT out of the project. That is a good decision:
> your clients are programs, and there are no user accounts. Learn JWT here, because interviewers ask about it. Do not
> build it into the project.

## Index

- [The picture](#the-picture)
- [Three ways to prove who you are](#three-ways-to-prove-who-you-are)
- [Four words that get mixed up](#four-words-that-get-mixed-up)
- [Passwords](#passwords)
- [API keys](#api-keys)
- [What a JWT is](#what-a-jwt-is)
- [Logging in, step by step](#logging-in-step-by-step)
- [Which algorithm](#which-algorithm)
- [What an attacker tries](#what-an-attacker-tries)
- [An analogy](#an-analogy)
- [Real numbers](#real-numbers)
- [What can go wrong](#what-can-go-wrong)
- [Try it](#try-it)
- [Recap](#recap)

## The picture

```mermaid
flowchart TD
    R["Request arrives"] --> A{"Proof there, and genuine?"}
    A -->|"no"| E1["401: I do not know you"]
    A -->|"yes"| B{"Is this person allowed to do this?"}
    B -->|"no"| E2["403: I know you, but no"]
    B -->|"yes"| C["Your endpoint"]
```

Text version: two questions, one after the other. "Who are you?" is **authentication**. "May you do this?" is
**authorization**. The names of the codes are misleading: 401 is called *Unauthorized*, but means "not authenticated".

## Three ways to prove who you are

| | API key | Session cookie | Token (JWT) |
|---|---|---|---|
| What the client sends | a long secret, always the same | a random number | a signed text with an expiry time |
| What the server does | compares it | looks the number up in a table | checks the signature, no table needed |
| Good for | program to program | a website with its own login | many services, mobile apps, single-page apps |
| Take it back | delete or change the key | delete the row: works at once | **hard**: it is valid until it expires |
| Effort | small | medium | large |

```mermaid
flowchart TD
    Q{"Who calls your API?"} -->|"a program, a script, a partner"| K["API key"]
    Q -->|"people, in a browser, one website"| S["session cookie"]
    Q -->|"people, several services or a mobile app"| J["OAuth2 login with JWT"]
```

## Four words that get mixed up

| Word | Can it be turned back? | Needs a key? | Purpose | Example |
|---|---|---|---|---|
| **Encoding** | yes, by everybody | no | transport | Base64 |
| **Hashing** | no | no | recognise something without storing it | SHA-256, Argon2 |
| **Signing** | the text stays readable | yes | nobody can change it unnoticed | HMAC, JWT |
| **Encrypting** | yes, with the key | yes | nobody can read it | AES |

The most common misunderstanding in interviews: **a normal JWT is signed, not encrypted.** Everybody who has it can read
what is inside.

## Passwords

Never store a password. Store a **hash**: a fingerprint that cannot be turned back. When somebody logs in, hash what they
typed and compare.

Not every hash is suitable. SHA-256 is made to be fast, and that helps the attacker:

| | SHA-256 | Argon2 |
|---|---|---|
| Speed on a laptop, one core | 500,000 to 1,000,000 per second | about 10 per second |
| Same password, same hash? | yes: one look at a table is enough | no: a random **salt** is mixed in |
| Made for | files, fingerprints | **passwords** |

If your user table is stolen, somebody can try a dictionary with millions of words. With Argon2, that takes tens of
thousands of times as long. In Python: `pwdlib` with Argon2, as the FastAPI documentation recommends. Older projects use `passlib`, `bcrypt`
or `werkzeug`.

```text
$argon2id$v=19$m=65536,t=3,p=4$4d/v09AfscXw5kfE9FZ/yg$FtHWpEg3HOMJaL/M6l209l+UXQfaeZ1+V8TPm1zyF2s
 └──┬───┘ └─┬─┘└──────┬───────┘└─────────┬──────────┘ └───────────────────┬─────────────────────┘
 recipe  version   how slow: 64 MB,    the salt                       the fingerprint
                   3 rounds
```

Everything that is needed for checking is in this one text. The salt is not a secret.

## API keys

The way of the example project, and of FLAME-Tool:

```python
api_key_header = APIKeyHeader(name="X-API-Key")


def require_api_key(
    key: Annotated[str, Security(api_key_header)],
    settings: SettingsDep,
) -> None:
    expected = settings.api_key.get_secret_value()
    # compare_digest takes the same time wherever the first difference is.
    if not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "APIKey"},
        )
```

1. **Make it** with `secrets.token_urlsafe(32)`, not by hand.
2. **Keep it** in `.env`. If you have many keys in a table, store only their SHA-256. (A fast hash is fine here: nobody can
   guess 32 random bytes with a dictionary.)
3. **Send it** in a header, never in the URL. URLs end up in logs and in the browser history.
4. **Compare it** with `secrets.compare_digest`. A normal `==` stops at the first different letter. Somebody who measures
   the time very precisely could guess the key letter by letter.
5. **Protect the router**, not every endpoint. Then nobody can forget it.

`APIKeyHeader` also tells `/docs` about the key: an **Authorize** button appears.

## What a JWT is

JWT = JSON Web Token, pronounced "jot". Three parts, joined by dots:

```text
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9 . eyJzdWIiOiI3IiwiZXhwIjoxNzk4NzMwNTg5fQ . XJU3XD1OCuvZGHComf3EG_agU...
└──────────────┬───────────────────┘   └──────────────┬────────────────────┘   └──────────┬─────────────┘
            header                                 payload                            signature
  {"alg": "HS256", "typ": "JWT"}         {"sub": "7", "exp": 1798730589}      made from header + payload + key
        readable by all                        readable by all                 only the server can make it
```

If somebody changes one letter of the payload, for example the user number, the signature does not fit any more. Only
somebody with the key can calculate a new one.

The entries of the payload are called **claims**. These names are standardised:

| Claim | Meaning | Advice |
|---|---|---|
| `sub` | subject: who is it about | the id of the user, as **text** |
| `exp` | expires at | always. Short: 15 to 30 minutes |
| `iat` | issued at | helpful |
| `iss`, `aud` | who made it, and who is it for | important with several services |
| `jti` | a number for this one token | if you want to block single tokens |

**Never put into a JWT:** passwords, or anything that the user must not see.

## Logging in, step by step

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant D as Database
    C->>A: POST /token (username, password)
    A->>D: find the user
    D-->>A: Argon2 hash
    A->>A: verify the password
    A-->>C: {"access_token": "eyJ...", "token_type": "bearer"}
    Note over C: the password is not needed any more
    C->>A: GET /me, Authorization: Bearer eyJ...
    A->>A: signature fine? not expired?
    A-->>C: 200 {"name": "Ada"}
    Note over C,A: 30 minutes later
    C->>A: GET /me, the same token
    A-->>C: 401, token expired
```

`Bearer` means "whoever carries this". A token is like a concert ticket: whoever has it gets in. So it must travel over
HTTPS only.

**OAuth2** is the larger framework around it. It describes several ways to get a token. The one above is the *password
flow*: simple, and only suitable when the login form and the API belong together. "Log in with Google" is another way, the
*authorization code flow*: there, your app never sees the password.

### Access and refresh

A short life limits the damage when a token is stolen. But nobody wants to log in every 15 minutes. So there are two
tokens:

| | Access token | Refresh token |
|---|---|---|
| Life | minutes | days or weeks |
| Sent with | every request | only to one address, to get a new access token |
| Stored on the server | no | yes, so that it can be blocked |

### Logging out

A JWT cannot be called back: the server does not keep a list. Three ways to live with it: a short life, a list of blocked
`jti`, or a version number in the user table that is raised when somebody logs out everywhere. All three except the first
need a look into the database, and then a session cookie would have been simpler. Say this in an interview, and you have
understood JWT.

## Which algorithm

| | HS256 | RS256, ES256, EdDSA |
|---|---|---|
| Keys | **one** shared secret | a pair: private and public |
| Who can check a token | only those who could also make one | everybody who has the public key |
| Use it | one application | several services |

When you check a token, **you** say which algorithm is allowed: `jwt.decode(token, key, algorithms=["HS256"])`. The
header of the token also names one, but it comes from the client. Some old libraries believed a header that said `none`,
and accepted tokens without any signature.

The key must be long: at least 32 bytes for HS256. PyJWT warns you when it is shorter.

## What an attacker tries

| Attack | Protection |
|---|---|
| Steal the token on the way | HTTPS everywhere |
| Change the payload | the signature |
| Use an old token | a short `exp` |
| Try many passwords | Argon2, and a limit for failed logins |
| Find out which user names exist | the same message for "wrong name" and "wrong password", and the same time |
| Read the key in the code | `.env`, never in Git |
| Send a token with `alg: none` | a fixed list in `algorithms=[...]` |
| Look at the data of others by changing the id | **check the owner**: is book list 12 yours? No library does this for you |

The last line is the most frequent serious mistake in real APIs. The login is perfect, and `GET /orders/1235` shows the
order of somebody else.

**CORS is not on this list.** It only tells *browsers* which websites may read your answers. It does not stop curl, Bruno,
or an attacker.

## An analogy

The API key is a house key: whoever has it gets in, and if it is lost, you change the lock. The session is a cloakroom
ticket with a number: worthless on its own, the attendant looks up what belongs to it. The JWT is a concert ticket with a
hologram: everything is printed on it, the doorman only checks the hologram and the date.

Where the analogy breaks: a paper ticket can be torn at the entrance. A JWT can be copied and used as often as you like,
until it expires.

## Real numbers

| What | Value |
|---|---|
| Argon2: make or check one hash | about 100 ms |
| SHA-256: small texts per second, one core | 500,000 to 1,000,000 |
| Length of a hash from `pwdlib` | 97 characters |
| Length of `token_urlsafe(32)` | 43 characters |
| Real life of a "15 minutes" token, made with `datetime.now()` in India | **5 hours 45 minutes** |

The last line is a real trap, see below. *(Laptop with 8 cores, pwdlib 0.4.2, PyJWT 2.15.1, 2026-12-31.)*

## What can go wrong

| You see | Reason | Fix |
|---|---|---|
| Tokens live hours too long, or are expired at once | `datetime.now()` without a time zone. PyJWT reads it as UTC | `datetime.now(UTC)` |
| `InvalidSubjectError` | `sub` is a number | `str(user.id)` |
| `DecodeError: ... value for the "algorithms" argument` | not given in `decode` | `algorithms=["HS256"]` |
| `InsecureKeyLengthWarning` | the key is shorter than 32 bytes | `secrets.token_urlsafe(32)` |
| Everybody is logged out after a restart | the key is generated at the start | a fixed key in `.env` |
| 422 at `/token` | JSON was sent, but the login form is form data | in Bruno: *Form URL Encoded* |
| 401 although the key is right | the header has another name, or a space at the end | compare it with `/docs` |

## Try it

[12 · JWT examples](12_JWT_Examples.ipynb) builds a JWT with nothing but the standard library, attacks it, and then
protects an API with it.

## Recap

- 401 = who are you? 403 = you may not.
- Programs use an API key. People log in and get a session or a token.
- Passwords: Argon2, never SHA-256.
- A JWT is signed, not encrypted. It cannot be called back, so it must expire soon.
- Always check who **owns** the thing that is asked for.

**Explain it back:** A colleague says: "We put the salary into the JWT. It is safe, because it is signed." What do you
answer?

Next: [12 · JWT examples](12_JWT_Examples.ipynb), then [13 · Testing with pytest](13_Testing_with_pytest.md)
