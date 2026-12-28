# Task Tracker

A small full-stack app for practicing test automation and CI/CD. It ships with
no tests, Dockerfiles or pipelines: those are the exercises.

- **Backend:** Python, FastAPI, SQLAlchemy, SQLite
- **Frontend:** React, Vite, plain JavaScript

## Run it

You need Python 3.12 and Node 22.12 or newer. Use two PowerShell windows.

Backend, from the repo root:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

Frontend, from the repo root:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and register with any address such as
`me@example.com`. API docs are at http://localhost:8000/docs.

To start with an empty database, stop the backend and delete `backend/app.db`.

### If port 8000 is already in use

Run the backend on another port and tell the frontend about it:

```powershell
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8010
```

```powershell
$env:VITE_API_URL = "http://localhost:8010"
npm run dev
```

## Configuration

Set these as environment variables before starting.

| Variable | Default | Use |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./app.db` | Database address |
| `SECRET_KEY` | A development-only value | Signs login tokens; set your own anywhere shared |
| `TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed frontend addresses, comma separated |
| `VITE_API_URL` | `http://localhost:8000` | Backend address used by the frontend |

`VITE_API_URL` is fixed when the frontend is built.

## Rules worth testing

| Task status | Can move to |
|---|---|
| `todo` | `in_progress` |
| `in_progress` | `done`, `todo` |
| `done` | `in_progress` |

Sending the current status again is accepted.

| Code | When |
|---|---|
| 401 | Missing, invalid or expired token; wrong email or password |
| 404 | Item is missing or belongs to another user |
| 409 | Email already registered, or disallowed status move |
| 422 | Invalid input |

The [design spec](docs/superpowers/specs/2026-12-28-task-tracker-design.md)
lists every limit and rule. Treat it as the requirements document.

## Where things are

| Path | Contains |
|---|---|
| `backend/app/rules.py` | Status rules, with no web or database code |
| `backend/app/services/` | Database work and ownership checks |
| `backend/app/routes/` | HTTP endpoints |
| `backend/app/database.py` | `get_db`, which tests can override |
| `frontend/src/api.js` | Every HTTP call |
| `frontend/src/pages/`, `frontend/src/components/` | UI |

## Exercises

1. **Backend unit tests (pytest).** Cover every status move in `rules.py`, then
   password and token handling in `security.py`. How do you test expiry without waiting?
2. **API integration tests (pytest, FastAPI `TestClient`).** Give each test a
   clean database. Cover success, each error code, and one user trying to reach
   another user's data.
3. **Frontend tests (Vitest, Testing Library).** Test `taskStatus.js`, then
   components with the API mocked: loading, empty, error and retry states.
4. **End-to-end tests (Playwright).** Register, log in, create a project and move
   a task to done. Then make the tests independent and safe to run in parallel.
5. **CI (GitHub Actions).** Run each test level on every pull request. Add
   linting, dependency caching, coverage, and Playwright traces on failure.
6. **Docker.** Write an image for each half and a Compose file. Run the
   end-to-end tests against the containers.
7. **Postgres in CI.** Add a driver, run the integration tests against a Postgres
   service, and compare the results with SQLite.
