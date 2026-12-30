# 2.1-fastapi-and-rest-apis

Capstone work for **fde-capstone-lavanya-kannan** - 2.1-fastapi-and-rest-apis

## Tasks

- [x] Complete assignment
- [x] Add notes
- [x] Submit for review

## What it does

An API for customer support tickets. Support agents can create, list, read and change tickets, and only an admin can delete one. Every ticket route needs an API key, and wrong data is rejected before it reaches the database.

## How this is used on the job

Help desk products such as Zendesk and Freshdesk offer an API like this. The website, the mobile app and other programs all use the same API, so the rules are written once, on the server. Later topics add GraphQL, a full test suite, AWS hosting and Docker to this same project.

## Run it

Needs Python 3.10 or later. Run every command from this topic's folder.

```bash
git clone https://github.com/GWC-Madhu/fde-capstone-lavanya-kannan
cd fde-capstone-lavanya-kannan/level-1-data-foundations/module-2-modern-apis/2.1-fastapi-and-rest-apis
pip install -r requirements.txt
python scripts/create_env.py             # makes .env with two random keys
python -m uvicorn app.main:app --reload  # starts the server
```

Open `http://127.0.0.1:8000/docs`, click **Authorize**, and paste a key from `.env`.

In a second terminal:

```bash
python -m scripts.smoke_test   # calls every route of the running server
python -m pytest               # 49 tests, no server needed
```

## Endpoints

| Job | Method and path | Success | Who | Can fail with |
|---|---|---|---|---|
| Create | `POST /tickets` | 201 | Agent, admin | 401, 422 |
| List | `GET /tickets` | 200 | Agent, admin | 401, 422 |
| Read one | `GET /tickets/{ticket_id}` | 200 | Agent, admin | 401, 404, 422 |
| Change | `PATCH /tickets/{ticket_id}` | 200 | Agent, admin | 401, 404, 409, 422 |
| Delete | `DELETE /tickets/{ticket_id}` | 204 | Admin | 401, 403, 404, 422 |
| Health check | `GET /health` | 200 | Anyone | 503 |

A body that cannot be read at all gives 400. An unexpected bug gives a short 500 reply.

The list can be filtered and paged: `/tickets?status=open&priority=high&limit=20&offset=0`.

## Result

The syllabus asks for two things. Both are checked on the running server, and the full output is in `results/smoke-test.txt`.

| Done when | How it is checked |
|---|---|
| Correct status codes on every route | `scripts/smoke_test.py` calls all 6 routes: 11 of 11 checks passed |
| Bad input rejected with 422 | 22 test cases with bad input in `tests/test_tickets.py` |

## Files

| File | Job |
|---|---|
| `app/main.py` | Creates the app, logging, CORS, health check |
| `app/config.py` | Reads the keys and settings from `.env` |
| `app/schemas.py` | What clients may send and what they get back |
| `app/models.py` | The database table |
| `app/database.py` | The database connection |
| `app/deps.py` | Shared dependencies: session, caller, admin check, ticket lookup |
| `app/routers/tickets.py` | The five ticket endpoints |
| `scripts/create_env.py` | Makes the `.env` file |
| `scripts/smoke_test.py` | Checks every route of a running server |
| `results/smoke-test.txt` | Saved output of the smoke test |
| `tests/` | Automatic tests with their own temporary database |

## Syllabus topics

| Topic | Where |
|---|---|
| Path and query parameters | `get_ticket()` in `deps.py`, `list_tickets()` in `routers/tickets.py` |
| Pydantic validation | `schemas.py` |
| Dependency injection | `deps.py`, used in `routers/tickets.py` |
| CORS middleware | `main.py` |
| CRUD endpoints | `routers/tickets.py` |

## Design choices

- **The key check is on the router, not on each endpoint.** A new ticket endpoint is protected even if someone forgets about security.
- **Unknown fields are refused.** A client cannot set `created_by` or `id`, and a spelling mistake gives a 422 and is not ignored.
- **A closed ticket must be reopened before it is changed.** Otherwise the API replies 409.
- **PATCH and no PUT.** An agent usually changes one thing, and a PUT that leaves out a field would reset it.
- **No secrets in the code.** The app does not start without its keys, and `.gitignore` keeps `.env` out of Git.
- **A 422 reply names the wrong fields, not the values.** The server log shows the same reasons, so customer data stays out of the log.
- **An unexpected error gives a short 500 reply.** The details go only to the log, with a request id to find them.

## Limits

- Two shared keys, not a login for each person. A larger system would use user accounts and tokens.
- SQLite is for one server. Topic 3.1 moves the data to a managed database.
- Tables are created at startup. A team would use a migration tool such as Alembic to change them later.
- No limit on the number of requests from one caller.

## Notes: what I learned

- **401 and 403 are different.** 401 means the API does not know who is calling. 403 means it knows, but the caller is not allowed.
- **PATCH needs `exclude_unset=True`.** Without it, the fields that were not sent would be overwritten with defaults.
- **A dependency runs before the endpoint.** If it raises an error, the endpoint never runs.
- **CORS is not security for the API.** It only tells browsers which websites may read the replies. The API key does the protecting.

## References

- [FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/)
- [FastAPI dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/)
- [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/)
- [SQLModel](https://sqlmodel.tiangolo.com/)
- [HTTP status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status)
