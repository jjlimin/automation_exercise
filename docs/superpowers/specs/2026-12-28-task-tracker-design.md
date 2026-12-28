# Task Tracker: Design

## Purpose

A small full-stack web app used as a practice target for automation engineering
skills: unit, integration and end-to-end tests, and CI/CD. The app is the thing
under test. The learner writes the tests and the pipeline.

### Success criteria

- The app runs locally on Windows with Python 3.12 and Node 22, following only the README.
- Every behavior in this spec works when exercised by hand.
- Business rules can be called without a server or database.
- UI elements can be found by role, label or text.
- The repo contains no tests, test tooling, Dockerfiles or CI workflows.

## Stack

- Backend: FastAPI, SQLAlchemy 2, Pydantic 2, Uvicorn.
- Database: SQLite by default, selected by `DATABASE_URL`. Models use only
  portable column types so that Postgres can be used later; the learner adds
  the Postgres driver at that point.
- Frontend: React with Vite, plain JavaScript, React Router, plain CSS.

## Structure

```
backend/
  requirements.txt
  app/
    main.py        app creation, CORS, router registration, /health
    config.py      settings read from environment variables
    database.py    engine, session, get_db dependency
    models.py      User, Project, Task
    schemas.py     request and response shapes
    security.py    password hashing, token creation and decoding
    rules.py       pure status transition rules
    services/      auth, projects, tasks: database work and ownership checks
    routes/        auth, projects, tasks: HTTP only
frontend/
  src/
    api.js         every HTTP call
    auth.jsx       login state and token storage
    pages/         Login, Register, Projects, ProjectTasks
    components/    task form, task item, filters, shared states
README.md
```

Routes call services; services call rules and the database. Services raise
domain errors, which are mapped to HTTP responses in one place. `rules.py`
imports neither FastAPI nor SQLAlchemy.

## Configuration

| Variable | Default | Use |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./app.db` | Database address |
| `SECRET_KEY` | A development-only value | Signs tokens |
| `TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed origins, comma separated |
| `VITE_API_URL` | `http://localhost:8000` | Backend address used by the frontend |

Tables are created at application startup. There are no migrations.

## Data

- **User:** id, email (unique, stored lowercase), password hash, created_at.
- **Project:** id, name (1 to 100 characters), owner_id, created_at.
- **Task:** id, project_id, title (1 to 200 characters), description (up to
  2000 characters, default empty), priority (`low`, `medium`, `high`; default
  `medium`), status (default `todo`), due_date (optional date), created_at.

Names and titles are trimmed before length is checked, so blank values are
rejected. Past due dates are allowed. Deleting a project deletes its tasks.
Project names need not be unique.

## API

| Method and path | Success | Notes |
|---|---|---|
| `GET /health` | 200 | `{"status": "ok"}`; no login needed |
| `POST /auth/register` | 201 | JSON email and password (8 to 72 characters, at most 72 bytes in UTF-8); returns the user without the hash |
| `POST /auth/login` | 200 | JSON email and password; returns `access_token` and `token_type` |
| `GET /auth/me` | 200 | Current user |
| `GET /projects` | 200 | Own projects, newest first |
| `POST /projects` | 201 | |
| `GET /projects/{id}` | 200 | |
| `DELETE /projects/{id}` | 204 | |
| `GET /projects/{id}/tasks` | 200 | Optional `status`, `priority`, `search`; newest first |
| `POST /projects/{id}/tasks` | 201 | New tasks always start as `todo`; a `status` field is rejected |
| `GET /tasks/{id}` | 200 | |
| `PATCH /tasks/{id}` | 200 | Changes only the fields sent, including status |
| `DELETE /tasks/{id}` | 204 | |

Filters combine with AND. Search is a case-insensitive substring match on the
title, with `%` and `_` treated literally. "Newest first" sorts by created_at,
then id, both descending. Unknown request fields are rejected.

### Status rules

| From | Allowed to |
|---|---|
| `todo` | `in_progress` |
| `in_progress` | `done`, `todo` |
| `done` | `in_progress` |

Sending the current status is accepted and changes nothing. When a `PATCH`
contains a disallowed status move, none of its fields are saved.

### Errors

Errors use FastAPI's `{"detail": ...}` shape.

| Code | When |
|---|---|
| 401 | Missing, invalid or expired token; wrong email or password (same message for both) |
| 404 | Item is missing or belongs to another user |
| 409 | Email already registered, or disallowed status move |
| 422 | Invalid input |

## Frontend

- **Register:** creates the account, then sends the user to login.
- **Login:** stores the token in `localStorage`, then opens the project list.
- **Projects:** list, create and delete projects.
- **Project tasks:** three columns by status; create, edit and delete tasks;
  filter by status and priority; search by title. Each task offers buttons
  only for its allowed status moves.

Visiting a protected page without a token redirects to login. A 401 on an
authenticated request clears the token and redirects to login. Log out clears
the token. Deletes ask for confirmation.

Pages that load data show a loading state, an empty state, and an error state
with a retry button. Failed form submissions show the server's message and
keep the entered values. Submit buttons are disabled while a request runs.

Inputs have labels, buttons have distinct accessible names, errors use
`role="alert"`, and loading messages use `role="status"`.

## README

Setup and run commands for Windows PowerShell, configuration, a link to the
interactive API docs at `/docs`, the status and error rules, and an ordered
exercise list without solutions: unit, integration, frontend component, e2e,
CI, Docker, then Postgres in CI.

## Verification

Before handover, the app is run and checked by hand against this spec: the API
through HTTP requests and the UI in a browser. Throwaway check scripts stay
outside the repo. The handover states that no automated tests ship with the app.

## Out of scope

Shared projects and roles, planted bugs, migrations, password reset, token
refresh, pagination and deployment.
