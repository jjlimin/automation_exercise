# Task Tracker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a small task tracker that the learner uses as a target for writing tests and CI/CD.

**Architecture:** FastAPI routes call services, which call pure rules and the database. A React single-page app talks to the API through one module. SQLite is the default database, selected by `DATABASE_URL`.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Pydantic 2, PyJWT, bcrypt, React 19, React Router 7, Vite 8.

**Spec:** `docs/superpowers/specs/2026-12-28-task-tracker-design.md`

## Global Constraints

- Runs on Windows with Python 3.12 and Node 22. The installed Node is 22.14.0, so React Router stays on version 7 (version 8 needs Node 22.22).
- The repo contains no tests, test tooling, Dockerfiles or CI workflows. Check scripts live outside it, in a temporary directory called `CHECKS` below.
- Frontend is plain JavaScript and plain CSS.
- `rules.py` imports neither FastAPI nor SQLAlchemy.
- Commit messages end with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`.

The usual "write a failing test first" step is replaced: each task's check script
is written first and run against the finished code, then kept out of the repo.

## Review Focus

- Search text containing `%`, `_` or non-English capitals: matches literally and ignores case.
- An id too large for the database: 422, never 500.
- A password over 72 bytes at login: 401, never 500.
- `PATCH` with an explicit `null` for a required field: 422, and nothing is saved.
- Fast typing in search: a slow, older response never replaces a newer one.

The first four are pinned in Task 1's check script, the last in Task 2's.

---

### Task 1: Backend API

**Files:** create everything under `backend/`.

**Interfaces:**
- Produces: the HTTP API in the spec, on port 8000. Errors are `{"detail": string}`, or `{"detail": [{"loc": [...], "msg": string}]}` for 422.

- [ ] **Step 1: Write the check script outside the repo**

`CHECKS/check_api.py`:

```python
"""Checks a running API. Usage: python check_api.py http://localhost:8000"""
import sys
import uuid

import httpx

client = httpx.Client(base_url=sys.argv[1], timeout=10)
failures = 0


def check(name, actual, expected):
    global failures
    ok = actual == expected
    failures += not ok
    print("ok  " if ok else "FAIL", name, "" if ok else f"got {actual!r}, want {expected!r}")


def call(method, path, token=None, **kwargs):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return client.request(method, path, headers=headers, **kwargs)


def new_user():
    creds = {"email": f"U{uuid.uuid4().hex}@Example.com", "password": "password123"}
    created = call("POST", "/auth/register", json=creds)
    check("register", created.status_code, 201)
    check("email lowercase", created.json()["email"], creds["email"].lower())
    check("no hash returned", set(created.json()), {"id", "email", "created_at"})
    check("duplicate email", call("POST", "/auth/register", json=creds).status_code, 409)
    return creds, call("POST", "/auth/login", json=creds).json()["access_token"]


check("health", call("GET", "/health").json(), {"status": "ok"})
creds, a = new_user()
_, b = new_user()

for label, password, code in [
    ("short password", "x" * 7, 422),
    ("73 bytes", "x" * 73, 422),
    ("72 chars over 72 bytes", "é" * 72, 422),
    ("72 bytes", "x" * 72, 201),
]:
    body = {"email": f"{uuid.uuid4().hex}@example.com", "password": password}
    check(label, call("POST", "/auth/register", json=body).status_code, code)

wrong = call("POST", "/auth/login", json={**creds, "password": "wrong-password"})
unknown = call("POST", "/auth/login", json={"email": "nobody@example.com", "password": "password123"})
check("wrong password", wrong.status_code, 401)
check("same login message", wrong.json(), unknown.json())
check("long login password", call("POST", "/auth/login", json={**creds, "password": "x" * 200}).status_code, 401)
check("no token", call("GET", "/projects").status_code, 401)
check("bad token", call("GET", "/projects", "nonsense").status_code, 401)
check("me", call("GET", "/auth/me", a).json()["email"], creds["email"].lower())

check("blank project", call("POST", "/projects", a, json={"name": "   "}).status_code, 422)
check("project 101 chars", call("POST", "/projects", a, json={"name": "x" * 101}).status_code, 422)
first = call("POST", "/projects", a, json={"name": "  First  "})
check("create project", (first.status_code, first.json()["name"]), (201, "First"))
second = call("POST", "/projects", a, json={"name": "Second"}).json()
pid = first.json()["id"]
check("newest first", [p["name"] for p in call("GET", "/projects", a).json()], ["Second", "First"])
check("others see nothing", call("GET", "/projects", b).json(), [])
for method, path in [("GET", ""), ("DELETE", ""), ("GET", "/tasks")]:
    check(f"other user {method}{path}", call(method, f"/projects/{pid}{path}", b).status_code, 404)
check("other user adds task", call("POST", f"/projects/{pid}/tasks", b, json={"title": "x"}).status_code, 404)
check("huge id", call("GET", f"/projects/{10**30}", a).status_code, 422)


def add(**body):
    return call("POST", f"/projects/{pid}/tasks", a, json=body)


created = add(title="  Buy MILK  ")
task = created.json()
check("create task", (created.status_code, task["title"], task["status"], task["priority"], task["description"], task["due_date"]),
      (201, "Buy MILK", "todo", "medium", "", None))
check("status on create", add(title="x", status="done").status_code, 422)
check("unknown field", add(title="x", nope=1).status_code, 422)
check("bad priority", add(title="x", priority="urgent").status_code, 422)
check("title 201", add(title="x" * 201).status_code, 422)
check("description 2001", add(title="x", description="x" * 2001).status_code, 422)
check("past due date", add(title="100% done_now", due_date="2001-01-01", priority="high").json()["due_date"], "2001-01-01")
add(title="ÉCOLE")


def titles(**params):
    return [t["title"] for t in call("GET", f"/projects/{pid}/tasks", a, params=params).json()]


check("tasks newest first", titles(), ["ÉCOLE", "100% done_now", "Buy MILK"])
check("search case", titles(search="milk"), ["Buy MILK"])
check("search percent", titles(search="%"), ["100% done_now"])
check("search underscore", titles(search="_"), ["100% done_now"])
check("search non-English", titles(search="école"), ["ÉCOLE"])
check("filters combine", titles(priority="high", search="milk"), [])
check("bad filter", call("GET", f"/projects/{pid}/tasks", a, params={"status": "nope"}).status_code, 422)

path = f"/tasks/{task['id']}"


def patch(**body):
    return call("PATCH", path, a, json=body)


check("todo to done", patch(status="done", title="Changed").status_code, 409)
check("nothing saved", call("GET", path, a).json(), task)
check("null title", patch(title=None, priority="high").status_code, 422)
check("null saved nothing", call("GET", path, a).json(), task)
for status in ["todo", "in_progress", "todo", "in_progress", "done", "done", "in_progress", "done"]:
    check(f"move to {status}", patch(status=status).json().get("status"), status)
check("done to todo", patch(status="todo").status_code, 409)
check("partial patch", patch(due_date="2030-05-01").json()["title"], "Buy MILK")
check("clear due date", patch(due_date=None).json()["due_date"], None)
for method in ["GET", "PATCH", "DELETE"]:
    kwargs = {"json": {"title": "x"}} if method == "PATCH" else {}
    check(f"other user task {method}", call(method, path, b, **kwargs).status_code, 404)

other = add(title="Goes with project").json()
check("delete task", call("DELETE", path, a).status_code, 204)
check("deleted task", call("GET", path, a).status_code, 404)
check("delete project", call("DELETE", f"/projects/{pid}", a).status_code, 204)
check("tasks deleted too", call("GET", f"/tasks/{other['id']}", a).status_code, 404)
check("other project kept", [p["id"] for p in call("GET", "/projects", a).json()], [second["id"]])

print("failures:", failures)
sys.exit(bool(failures))
```

- [ ] **Step 2: Create the backend files**

`backend/requirements.txt`:

```text
fastapi~=0.170.0
uvicorn~=0.58.0
sqlalchemy~=2.1.10
pydantic~=2.14.4
pyjwt~=2.15.1
bcrypt~=5.1.0
email-validator~=2.4.0
```

`backend/app/__init__.py`, `backend/app/services/__init__.py` and
`backend/app/routes/__init__.py` are empty.

`backend/app/config.py`:

```python
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")
SECRET_KEY = os.getenv("SECRET_KEY", "development-only-secret-key-change-me-0123456789")
TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", "60"))
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
```

`backend/app/rules.py`:

```python
"""Business rules with no web or database dependencies."""
from typing import Literal

TaskStatus = Literal["todo", "in_progress", "done"]
TaskPriority = Literal["low", "medium", "high"]

ALLOWED_MOVES: dict[str, set[str]] = {
    "todo": {"in_progress"},
    "in_progress": {"done", "todo"},
    "done": {"in_progress"},
}


def can_move(current: str, new: str) -> bool:
    """Return whether a task may go from one status to another."""
    return new == current or new in ALLOWED_MOVES[current]
```

`backend/app/errors.py`:

```python
"""Errors raised by services. main.py maps them to HTTP responses."""


class DomainError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotAuthenticated(DomainError):
    pass


class NotFound(DomainError):
    pass


class Conflict(DomainError):
    pass
```

`backend/app/database.py`:

```python
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL


class Base(DeclarativeBase):
    pass


is_sqlite = DATABASE_URL.startswith("sqlite")
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if is_sqlite else {},
)
SessionLocal = sessionmaker(bind=engine)


def _lower(value):
    return None if value is None else value.lower()


if is_sqlite:

    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _record):
        # SQLite's own lower() only handles ASCII letters.
        connection.create_function("lower", 1, _lower, deterministic=True)
        connection.execute("PRAGMA foreign_keys=ON")


def get_db():
    with SessionLocal() as db:
        yield db
```

`backend/app/models.py`:

```python
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    tasks: Mapped[list["Task"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(2000), default="")
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    status: Mapped[str] = mapped_column(String(20), default="todo")
    due_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    project: Mapped[Project] = relationship(back_populates="tasks")
```

`backend/app/schemas.py`:

```python
from datetime import date, datetime, timezone
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
)

from app.rules import TaskPriority, TaskStatus


def _as_utc(value: datetime) -> datetime:
    """SQLite drops the timezone, so put it back."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _fits_bcrypt(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password must be at most 72 bytes")
    return value


Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[
    str, Field(min_length=8, max_length=72), AfterValidator(_fits_bcrypt)
]
ProjectName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
TaskTitle = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
TaskDescription = Annotated[str, Field(max_length=2000)]
UtcDatetime = Annotated[datetime, AfterValidator(_as_utc)]


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ResponseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RegisterRequest(RequestModel):
    email: Email
    password: NewPassword


class LoginRequest(RequestModel):
    email: Email
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(ResponseModel):
    id: int
    email: str
    created_at: UtcDatetime


class ProjectCreate(RequestModel):
    name: ProjectName


class ProjectResponse(ResponseModel):
    id: int
    name: str
    created_at: UtcDatetime


class TaskCreate(RequestModel):
    title: TaskTitle
    description: TaskDescription = ""
    priority: TaskPriority = "medium"
    due_date: date | None = None


class TaskUpdate(RequestModel):
    """Every field may be left out, but only due_date may be null."""

    title: TaskTitle = None
    description: TaskDescription = None
    priority: TaskPriority = None
    status: TaskStatus = None
    due_date: date | None = None


class TaskResponse(ResponseModel):
    id: int
    project_id: int
    title: str
    description: str
    priority: TaskPriority
    status: TaskStatus
    due_date: date | None
    created_at: UtcDatetime
```

`backend/app/security.py`:

```python
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import SECRET_KEY, TOKEN_EXPIRE_MINUTES
from app.errors import NotAuthenticated

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    encoded = password.encode("utf-8")
    if len(encoded) > 72:
        return False
    return bcrypt.checkpw(encoded, password_hash.encode("ascii"))


def create_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET_KEY, ALGORITHM)


def read_token(token: str) -> int:
    """Return the user id held in a valid token."""
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise NotAuthenticated("Invalid or expired token") from None
```

`backend/app/services/auth.py`:

```python
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import Conflict, NotAuthenticated
from app.models import User
from app.security import create_token, hash_password, read_token, verify_password


def register(db: Session, email: str, password: str) -> User:
    user = User(email=email, password_hash=hash_password(password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("Email is already registered") from None
    return user


def login(db: Session, email: str, password: str) -> str:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(password, user.password_hash):
        raise NotAuthenticated("Wrong email or password")
    return create_token(user.id)


def get_user_by_token(db: Session, token: str) -> User:
    user = db.get(User, read_token(token))
    if user is None:
        raise NotAuthenticated("Invalid or expired token")
    return user
```

`backend/app/services/projects.py`:

```python
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import NotFound
from app.models import Project, User


def list_projects(db: Session, user: User) -> list[Project]:
    query = (
        select(Project)
        .where(Project.owner_id == user.id)
        .order_by(Project.created_at.desc(), Project.id.desc())
    )
    return list(db.scalars(query))


def create_project(db: Session, user: User, name: str) -> Project:
    project = Project(name=name, owner_id=user.id)
    db.add(project)
    db.commit()
    return project


def get_project(db: Session, user: User, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None or project.owner_id != user.id:
        raise NotFound("Project not found")
    return project


def delete_project(db: Session, user: User, project_id: int) -> None:
    db.delete(get_project(db, user, project_id))
    db.commit()
```

`backend/app/services/tasks.py`:

```python
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import Conflict, NotFound
from app.models import Task, User
from app.rules import can_move
from app.services.projects import get_project


def list_tasks(
    db: Session,
    user: User,
    project_id: int,
    status: str | None = None,
    priority: str | None = None,
    search: str | None = None,
) -> list[Task]:
    project = get_project(db, user, project_id)
    query = select(Task).where(Task.project_id == project.id)
    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
    if search:
        query = query.where(
            func.lower(Task.title).contains(search.lower(), autoescape=True)
        )
    return list(db.scalars(query.order_by(Task.created_at.desc(), Task.id.desc())))


def create_task(db: Session, user: User, project_id: int, fields: dict) -> Task:
    project = get_project(db, user, project_id)
    task = Task(project_id=project.id, **fields)
    db.add(task)
    db.commit()
    return task


def get_task(db: Session, user: User, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.project.owner_id != user.id:
        raise NotFound("Task not found")
    return task


def update_task(db: Session, user: User, task_id: int, changes: dict) -> Task:
    task = get_task(db, user, task_id)
    new_status = changes.get("status", task.status)
    if not can_move(task.status, new_status):
        raise Conflict(f"Cannot move task from {task.status} to {new_status}")
    for name, value in changes.items():
        setattr(task, name, value)
    db.commit()
    return task


def delete_task(db: Session, user: User, task_id: int) -> None:
    db.delete(get_task(db, user, task_id))
    db.commit()
```

`backend/app/routes/dependencies.py`:

```python
from typing import Annotated

from fastapi import Depends, Path
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import NotAuthenticated
from app.models import User
from app.services import auth

bearer = HTTPBearer(auto_error=False)

Database = Annotated[Session, Depends(get_db)]
# Upper limit is the largest id the database column can hold.
ItemId = Annotated[int, Path(ge=1, le=2**31 - 1)]


def get_current_user(
    db: Database,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise NotAuthenticated("Not authenticated")
    return auth.get_user_by_token(db, credentials.credentials)


CurrentUser = Annotated[User, Depends(get_current_user)]
```

`backend/app/routes/auth.py`:

```python
from fastapi import APIRouter

from app.routes.dependencies import CurrentUser, Database
from app.schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services import auth

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=UserResponse)
def register(body: RegisterRequest, db: Database):
    return auth.register(db, body.email, body.password)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Database):
    return TokenResponse(access_token=auth.login(db, body.email, body.password))


@router.get("/me", response_model=UserResponse)
def me(user: CurrentUser):
    return user
```

`backend/app/routes/projects.py`:

```python
from fastapi import APIRouter

from app.routes.dependencies import CurrentUser, Database, ItemId
from app.schemas import ProjectCreate, ProjectResponse
from app.services import projects

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectResponse])
def list_projects(db: Database, user: CurrentUser):
    return projects.list_projects(db, user)


@router.post("", status_code=201, response_model=ProjectResponse)
def create_project(body: ProjectCreate, db: Database, user: CurrentUser):
    return projects.create_project(db, user, body.name)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: ItemId, db: Database, user: CurrentUser):
    return projects.get_project(db, user, project_id)


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: ItemId, db: Database, user: CurrentUser) -> None:
    projects.delete_project(db, user, project_id)
```

`backend/app/routes/tasks.py`:

```python
from fastapi import APIRouter

from app.routes.dependencies import CurrentUser, Database, ItemId
from app.rules import TaskPriority, TaskStatus
from app.schemas import TaskCreate, TaskResponse, TaskUpdate
from app.services import tasks

router = APIRouter(tags=["tasks"])


@router.get("/projects/{project_id}/tasks", response_model=list[TaskResponse])
def list_tasks(
    project_id: ItemId,
    db: Database,
    user: CurrentUser,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    search: str | None = None,
):
    return tasks.list_tasks(db, user, project_id, status, priority, search)


@router.post(
    "/projects/{project_id}/tasks", status_code=201, response_model=TaskResponse
)
def create_task(project_id: ItemId, body: TaskCreate, db: Database, user: CurrentUser):
    return tasks.create_task(db, user, project_id, body.model_dump())


@router.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: ItemId, db: Database, user: CurrentUser):
    return tasks.get_task(db, user, task_id)


@router.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: ItemId, body: TaskUpdate, db: Database, user: CurrentUser):
    return tasks.update_task(db, user, task_id, body.model_dump(exclude_unset=True))


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: ItemId, db: Database, user: CurrentUser) -> None:
    tasks.delete_task(db, user, task_id)
```

`backend/app/main.py`:

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import models  # noqa: F401  (registers tables)
from app.config import CORS_ORIGINS
from app.database import Base, engine
from app.errors import Conflict, DomainError, NotAuthenticated, NotFound
from app.routes import auth, projects, tasks

STATUS_CODES = {NotAuthenticated: 401, NotFound: 404, Conflict: 409}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Task Tracker", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(DomainError)
def handle_domain_error(_request: Request, error: DomainError) -> JSONResponse:
    status_code = STATUS_CODES[type(error)]
    headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
    return JSONResponse({"detail": error.message}, status_code, headers)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tasks.router)
```

- [ ] **Step 3: Install and run the check**

From `backend/`: `python -m venv .venv`, then
`.venv\Scripts\python -m pip install -r requirements.txt`. Install `httpx` in a
separate environment under `CHECKS`. Start the server with `DATABASE_URL`
pointing at a new file under `CHECKS`:
`.venv\Scripts\python -m uvicorn app.main:app --port 8000`.

Run: `python CHECKS/check_api.py http://127.0.0.1:8000`
Expected: `failures: 0`

- [ ] **Step 4: Commit**

```bash
git add backend
git commit -m "feat: add task tracker API"
```

---

### Task 2: Frontend

**Files:** create everything under `frontend/`.

**Interfaces:**
- Consumes: the API from Task 1.
- Produces: the UI on `http://localhost:5173`.

- [ ] **Step 1: Write the check script outside the repo**

Install `playwright-core` under `CHECKS`; it drives the Edge browser already on
Windows, so there is no browser download.

`CHECKS/check_ui.mjs`:

```js
import assert from 'node:assert/strict'
import { chromium } from 'playwright-core'

const base = 'http://localhost:5173'
const api = 'http://localhost:8000'
const browser = await chromium.launch({ channel: 'msedge' })
const page = await browser.newPage()
page.setDefaultTimeout(5000)
const problems = []
page.on('pageerror', (error) => problems.push(error.message))
page.on('dialog', (dialog) => dialog.accept())
const button = (name) => page.getByRole('button', { name, exact: true })
const alertText = (text) => page.getByRole('alert').filter({ hasText: text }).waitFor()
const step = async (name, run) => {
  await run()
  console.log('ok  ', name)
}

try {
  const email = `ui${Date.now()}@example.com`
  await step('protected page redirects to login', async () => {
    await page.goto(`${base}/projects`)
    await page.waitForURL('**/login')
  })
  await step('failed login shows message and keeps email', async () => {
    await page.getByLabel('Email').fill(email)
    await page.getByLabel('Password').fill('password123')
    await button('Log in').click()
    await alertText('Wrong email or password')
    assert.equal(await page.getByLabel('Email').inputValue(), email)
  })
  await step('register then log in', async () => {
    await page.getByRole('link', { name: 'Register' }).click()
    await page.getByLabel('Email').fill(email)
    await page.getByLabel('Password').fill('password123')
    await button('Register').click()
    await page.waitForURL('**/login')
    await page.getByLabel('Email').fill(email)
    await page.getByLabel('Password').fill('password123')
    await button('Log in').click()
    await page.getByText('No projects yet.').waitFor()
  })
  await step('create and open project', async () => {
    await page.getByLabel('Project name').fill('   ')
    await button('Add project').click()
    await alertText('name')
    await page.getByLabel('Project name').fill('Home')
    await button('Add project').click()
    await page.getByRole('link', { name: 'Home' }).click()
    await page.getByRole('heading', { name: 'Home' }).waitFor()
    await page.getByText('No tasks yet.').waitFor()
  })
  await step('create task', async () => {
    const form = page.getByRole('form', { name: 'New task' })
    await form.getByLabel('Title').fill('Buy milk')
    await form.getByLabel('Due date').fill('2030-05-01')
    await button('Add task').click()
    await page.getByRole('region', { name: 'To do' }).getByText('Buy milk').waitFor()
    assert.equal(await form.getByLabel('Title').inputValue(), '')
  })
  await step('status moves', async () => {
    assert.equal(await button('Complete Buy milk').count(), 0)
    await button('Start Buy milk').click()
    await page.getByRole('region', { name: 'In progress' }).getByText('Buy milk').waitFor()
    await button('Complete Buy milk').click()
    await page.getByRole('region', { name: 'Done' }).getByText('Buy milk').waitFor()
    await button('Reopen Buy milk').click()
    await button('Move back Buy milk').click()
    await button('Start Buy milk').waitFor()
  })
  await step('edit task', async () => {
    await button('Edit Buy milk').click()
    const form = page.getByRole('form', { name: 'Edit Buy milk' })
    await form.getByLabel('Title').fill('Buy bread')
    await form.getByLabel('Due date').fill('')
    await form.getByRole('button', { name: 'Save changes' }).click()
    await button('Edit Buy bread').waitFor()
    assert.equal(await page.getByText('2030-05-01').count(), 0)
  })
  await step('filters and search', async () => {
    const filters = page.getByRole('search')
    await filters.getByLabel('Priority').selectOption('high')
    await page.getByText('No tasks match these filters.').waitFor()
    await filters.getByLabel('Priority').selectOption('')
    await button('Edit Buy bread').waitFor()
  })
  await step('older slow search response is ignored', async () => {
    let sawSlow
    const slowDone = new Promise((resolve) => (sawSlow = resolve))
    await page.route('**/tasks?search=zzz', async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 800))
      await route.continue()
      sawSlow()
    })
    const search = page.getByRole('search').getByLabel('Search titles')
    await search.fill('zzz')
    await search.fill('bread')
    await button('Edit Buy bread').waitFor()
    await slowDone
    await page.waitForTimeout(400)
    assert.equal(await button('Edit Buy bread').count(), 1)
    await search.fill('')
  })
  await step('load error and retry', async () => {
    await page.route(`${api}/projects`, (route) => route.abort())
    await page.getByRole('link', { name: 'All projects' }).click()
    await alertText('Could not reach the server')
    await page.unroute(`${api}/projects`)
    await button('Retry').click()
    await page.getByRole('link', { name: 'Home' }).click()
  })
  await step('delete task and project', async () => {
    await button('Delete Buy bread').click()
    await page.getByText('No tasks yet.').waitFor()
    await page.getByRole('link', { name: 'All projects' }).click()
    await button('Delete Home').click()
    await page.getByText('No projects yet.').waitFor()
  })
  await step('expired token returns to login', async () => {
    await page.evaluate(() => localStorage.setItem('token', 'expired'))
    await page.reload()
    await page.waitForURL('**/login')
    assert.equal(await page.evaluate(() => localStorage.getItem('token')), null)
  })
  await step('log out', async () => {
    await page.getByLabel('Email').fill(email)
    await page.getByLabel('Password').fill('password123')
    await button('Log in').click()
    await button('Log out').click()
    await page.waitForURL('**/login')
  })
  assert.deepEqual(problems, [])
  console.log('all passed')
} finally {
  await browser.close()
}
```

- [ ] **Step 2: Create the frontend files**

`frontend/package.json`:

```json
{
  "name": "task-tracker-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^19.3.1",
    "react-dom": "^19.3.1",
    "react-router": "^7.0.0"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^6.4.0",
    "vite": "^8.4.6"
  }
}
```

`frontend/vite.config.js`:

```js
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The backend only allows port 5173 by default, so fail instead of switching.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true },
})
```

`frontend/index.html`:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Task Tracker</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
```

`frontend/src/main.jsx`:

```jsx
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import App from './App.jsx'
import './styles.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
)
```

`frontend/src/App.jsx`:

```jsx
import { Navigate, Route, Routes } from 'react-router'
import { RequireAuth } from './auth.jsx'
import Login from './pages/Login.jsx'
import Projects from './pages/Projects.jsx'
import ProjectTasks from './pages/ProjectTasks.jsx'
import Register from './pages/Register.jsx'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<RequireAuth />}>
        <Route path="/projects" element={<Projects />} />
        <Route path="/projects/:projectId" element={<ProjectTasks />} />
      </Route>
      <Route path="*" element={<Navigate to="/projects" replace />} />
    </Routes>
  )
}
```

`frontend/src/session.js`:

```js
// Holds the login token and tells subscribers when it changes.
const KEY = 'token'
const listeners = new Set()

const notify = () => listeners.forEach((listener) => listener())

export const getToken = () => localStorage.getItem(KEY)

export function setToken(token) {
  localStorage.setItem(KEY, token)
  notify()
}

export function clearToken() {
  localStorage.removeItem(KEY)
  notify()
}

export function subscribe(listener) {
  listeners.add(listener)
  // Fires when another browser tab logs in or out.
  window.addEventListener('storage', listener)
  return () => {
    listeners.delete(listener)
    window.removeEventListener('storage', listener)
  }
}
```

`frontend/src/auth.jsx`:

```jsx
import { useSyncExternalStore } from 'react'
import { Navigate, Outlet } from 'react-router'
import { clearToken, getToken, subscribe } from './session.js'

export const useToken = () => useSyncExternalStore(subscribe, getToken)

export function RequireAuth() {
  const token = useToken()
  if (!token) return <Navigate to="/login" replace />
  return (
    <>
      <header className="topbar">
        <strong>Task Tracker</strong>
        <button type="button" onClick={clearToken}>Log out</button>
      </header>
      {/* A different token means a different login, so start pages afresh. */}
      <Outlet key={token} />
    </>
  )
}
```

`frontend/src/api.js`:

```js
import { clearToken, getToken } from './session.js'

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function errorMessage(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map(({ loc, msg }) => `${loc.at(-1)}: ${msg}`).join('. ')
  }
  return 'Something went wrong.'
}

async function request(path, { method = 'GET', body, auth = true } = {}) {
  const token = auth ? getToken() : null
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  if (body) headers['Content-Type'] = 'application/json'

  let response
  try {
    response = await fetch(BASE_URL + path, {
      method,
      headers,
      body: body && JSON.stringify(body),
    })
  } catch {
    throw new ApiError('Could not reach the server.', 0)
  }

  if (response.status === 204) return null
  const data = await response.json().catch(() => null)
  if (response.ok) return data
  // Skip if the user has logged in again since this request started.
  if (response.status === 401 && auth && token === getToken()) clearToken()
  throw new ApiError(errorMessage(data?.detail), response.status)
}

export const register = (email, password) =>
  request('/auth/register', { method: 'POST', body: { email, password }, auth: false })

export const login = (email, password) =>
  request('/auth/login', { method: 'POST', body: { email, password }, auth: false })

export const listProjects = () => request('/projects')

export const getProject = (id) => request(`/projects/${encodeURIComponent(id)}`)

export const createProject = (name) => request('/projects', { method: 'POST', body: { name } })

export const deleteProject = (id) => request(`/projects/${id}`, { method: 'DELETE' })

export function listTasks(projectId, filters = {}) {
  const used = Object.entries(filters).filter(([, value]) => value)
  const query = new URLSearchParams(used).toString()
  return request(`/projects/${projectId}/tasks${query && `?${query}`}`)
}

export const createTask = (projectId, task) =>
  request(`/projects/${projectId}/tasks`, { method: 'POST', body: task })

export const updateTask = (id, changes) =>
  request(`/tasks/${id}`, { method: 'PATCH', body: changes })

export const deleteTask = (id) => request(`/tasks/${id}`, { method: 'DELETE' })
```

`frontend/src/taskStatus.js`:

```js
export const STATUSES = [
  { value: 'todo', label: 'To do' },
  { value: 'in_progress', label: 'In progress' },
  { value: 'done', label: 'Done' },
]

// Mirrors ALLOWED_MOVES in backend/app/rules.py.
const MOVES = {
  todo: [{ to: 'in_progress', label: 'Start' }],
  in_progress: [
    { to: 'done', label: 'Complete' },
    { to: 'todo', label: 'Move back' },
  ],
  done: [{ to: 'in_progress', label: 'Reopen' }],
}

export const movesFrom = (status) => MOVES[status]
```

`frontend/src/hooks.js`:

```js
import { useCallback, useEffect, useRef, useState } from 'react'

// Loads data and ignores responses that a newer request has replaced.
// `load` must keep the same identity until its inputs change.
export function useLoad(load) {
  const [state, setState] = useState({ loading: true })
  const latest = useRef(0)

  const reload = useCallback(async () => {
    const id = ++latest.current
    setState(({ data }) => ({ data, loading: true }))
    try {
      const data = await load()
      if (id === latest.current) setState({ data, loading: false })
    } catch (error) {
      if (id === latest.current) setState({ error: error.message, loading: false })
    }
  }, [load])

  useEffect(() => {
    reload()
    return () => {
      latest.current++
    }
  }, [reload])

  return { ...state, reload }
}

// Runs a user action while tracking whether it is busy or failed.
export function useAction() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function run(action) {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (caught) {
      setError(caught.message)
    } finally {
      setBusy(false)
    }
  }

  return { busy, error, run }
}
```

`frontend/src/components/states.jsx`:

```jsx
export const Loading = () => <p role="status">Loading…</p>

export const ErrorMessage = ({ message }) =>
  message ? <p role="alert" className="error">{message}</p> : null

export const LoadError = ({ message, onRetry }) => (
  <div>
    <ErrorMessage message={message} />
    <button type="button" onClick={onRetry}>Retry</button>
  </div>
)
```

`frontend/src/components/CredentialsForm.jsx`:

```jsx
import { useState } from 'react'
import { useAction } from '../hooks.js'
import { ErrorMessage } from './states.jsx'

export default function CredentialsForm({ submitLabel, passwordProps, onSubmit }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const { busy, error, run } = useAction()

  function handleSubmit(event) {
    event.preventDefault()
    run(() => onSubmit(email, password))
  }

  return (
    <form onSubmit={handleSubmit} className="stack">
      <label>
        Email
        <input
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
      </label>
      <label>
        Password
        <input
          type="password"
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          {...passwordProps}
        />
      </label>
      <ErrorMessage message={error} />
      <button type="submit" disabled={busy}>{submitLabel}</button>
    </form>
  )
}
```

`frontend/src/components/TaskForm.jsx`:

```jsx
import { useState } from 'react'
import { useAction } from '../hooks.js'
import { ErrorMessage } from './states.jsx'

const EMPTY = { title: '', description: '', priority: 'medium', due_date: '' }

export default function TaskForm({ name, task, submitLabel, onSubmit, onCancel }) {
  const [values, setValues] = useState(() =>
    task
      ? {
          title: task.title,
          description: task.description,
          priority: task.priority,
          due_date: task.due_date ?? '',
        }
      : EMPTY,
  )
  const { busy, error, run } = useAction()

  const field = (key) => ({
    value: values[key],
    onChange: (event) => setValues({ ...values, [key]: event.target.value }),
  })

  function handleSubmit(event) {
    event.preventDefault()
    run(async () => {
      await onSubmit({ ...values, due_date: values.due_date || null })
      if (!task) setValues(EMPTY)
    })
  }

  return (
    <form aria-label={name} onSubmit={handleSubmit} className="stack">
      <label>
        Title
        <input required maxLength={200} {...field('title')} />
      </label>
      <label>
        Description
        <textarea rows={2} maxLength={2000} {...field('description')} />
      </label>
      <label>
        Priority
        <select {...field('priority')}>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
        </select>
      </label>
      <label>
        Due date
        <input type="date" {...field('due_date')} />
      </label>
      <ErrorMessage message={error} />
      <div className="row">
        <button type="submit" disabled={busy}>{submitLabel}</button>
        {onCancel && <button type="button" onClick={onCancel}>Cancel</button>}
      </div>
    </form>
  )
}
```

`frontend/src/components/TaskItem.jsx`:

```jsx
import { useState } from 'react'
import * as api from '../api.js'
import { useAction } from '../hooks.js'
import { movesFrom } from '../taskStatus.js'
import { ErrorMessage } from './states.jsx'
import TaskForm from './TaskForm.jsx'

export default function TaskItem({ task, onChanged }) {
  const [editing, setEditing] = useState(false)
  const { busy, error, run } = useAction()

  if (editing) {
    return (
      <li className="card">
        <TaskForm
          name={`Edit ${task.title}`}
          task={task}
          submitLabel="Save changes"
          onCancel={() => setEditing(false)}
          onSubmit={async (values) => {
            await api.updateTask(task.id, values)
            await onChanged()
            setEditing(false)
          }}
        />
      </li>
    )
  }

  const move = (status) =>
    run(async () => {
      await api.updateTask(task.id, { status })
      await onChanged()
    })

  function remove() {
    if (!window.confirm(`Delete task "${task.title}"?`)) return
    run(async () => {
      await api.deleteTask(task.id)
      await onChanged()
    })
  }

  return (
    <li className="card">
      <h3>{task.title}</h3>
      {task.description && <p className="description">{task.description}</p>}
      <p className="muted">Priority: {task.priority}</p>
      {task.due_date && <p className="muted">Due: {task.due_date}</p>}
      <ErrorMessage message={error} />
      <div className="row">
        {movesFrom(task.status).map(({ to, label }) => (
          <button
            key={to}
            type="button"
            disabled={busy}
            aria-label={`${label} ${task.title}`}
            onClick={() => move(to)}
          >
            {label}
          </button>
        ))}
        <button
          type="button"
          disabled={busy}
          aria-label={`Edit ${task.title}`}
          onClick={() => setEditing(true)}
        >
          Edit
        </button>
        <button
          type="button"
          disabled={busy}
          aria-label={`Delete ${task.title}`}
          onClick={remove}
        >
          Delete
        </button>
      </div>
    </li>
  )
}
```

`frontend/src/components/TaskFilters.jsx`:

```jsx
import { STATUSES } from '../taskStatus.js'

export default function TaskFilters({ filters, onChange }) {
  const field = (key) => ({
    value: filters[key],
    onChange: (event) => onChange({ ...filters, [key]: event.target.value }),
  })

  return (
    <div role="search" className="row">
      <label>
        Search titles
        <input type="search" {...field('search')} />
      </label>
      <label>
        Status
        <select {...field('status')}>
          <option value="">All</option>
          {STATUSES.map(({ value, label }) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </label>
      <label>
        Priority
        <select {...field('priority')}>
          <option value="">All</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
        </select>
      </label>
    </div>
  )
}
```

`frontend/src/pages/Login.jsx`:

```jsx
import { Link, Navigate, useLocation } from 'react-router'
import * as api from '../api.js'
import { useToken } from '../auth.jsx'
import CredentialsForm from '../components/CredentialsForm.jsx'
import { setToken } from '../session.js'

export default function Login() {
  const { state } = useLocation()
  // Storing the token re-renders this page, which then leaves for the projects.
  if (useToken()) return <Navigate to="/projects" replace />

  return (
    <main className="narrow">
      <h1>Log in</h1>
      {state?.registered && <p role="status">Account created. You can log in now.</p>}
      <CredentialsForm
        submitLabel="Log in"
        passwordProps={{ autoComplete: 'current-password' }}
        onSubmit={async (email, password) => {
          const { access_token } = await api.login(email, password)
          setToken(access_token)
        }}
      />
      <p>No account? <Link to="/register">Register</Link></p>
    </main>
  )
}
```

`frontend/src/pages/Register.jsx`:

```jsx
import { Link, Navigate, useNavigate } from 'react-router'
import * as api from '../api.js'
import { useToken } from '../auth.jsx'
import CredentialsForm from '../components/CredentialsForm.jsx'

export default function Register() {
  const navigate = useNavigate()
  if (useToken()) return <Navigate to="/projects" replace />

  return (
    <main className="narrow">
      <h1>Register</h1>
      <CredentialsForm
        submitLabel="Register"
        passwordProps={{ autoComplete: 'new-password', minLength: 8, maxLength: 72 }}
        onSubmit={async (email, password) => {
          await api.register(email, password)
          navigate('/login', { state: { registered: true } })
        }}
      />
      <p>Have an account? <Link to="/login">Log in</Link></p>
    </main>
  )
}
```

`frontend/src/pages/Projects.jsx`:

```jsx
import { useState } from 'react'
import { Link } from 'react-router'
import * as api from '../api.js'
import { ErrorMessage, Loading, LoadError } from '../components/states.jsx'
import { useAction, useLoad } from '../hooks.js'

export default function Projects() {
  const { data: projects, loading, error, reload } = useLoad(api.listProjects)
  const [name, setName] = useState('')
  const creating = useAction()
  const deleting = useAction()

  function handleCreate(event) {
    event.preventDefault()
    creating.run(async () => {
      await api.createProject(name)
      setName('')
      await reload()
    })
  }

  function handleDelete(project) {
    if (!window.confirm(`Delete project "${project.name}" and all its tasks?`)) return
    deleting.run(async () => {
      await api.deleteProject(project.id)
      await reload()
    })
  }

  return (
    <main>
      <h1>Projects</h1>
      <form onSubmit={handleCreate} className="stack">
        <label>
          Project name
          <input
            required
            maxLength={100}
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </label>
        <ErrorMessage message={creating.error} />
        <button type="submit" disabled={creating.busy}>Add project</button>
      </form>
      <ErrorMessage message={deleting.error} />
      {error && <LoadError message={error} onRetry={reload} />}
      {loading && !projects && <Loading />}
      {projects?.length === 0 && <p>No projects yet.</p>}
      {projects?.length > 0 && (
        <ul className="list" aria-label="Projects">
          {projects.map((project) => (
            <li key={project.id} className="card row">
              <Link to={`/projects/${project.id}`}>{project.name}</Link>
              <button
                type="button"
                disabled={deleting.busy}
                aria-label={`Delete ${project.name}`}
                onClick={() => handleDelete(project)}
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </main>
  )
}
```

`frontend/src/pages/ProjectTasks.jsx`:

```jsx
import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router'
import * as api from '../api.js'
import { Loading, LoadError } from '../components/states.jsx'
import TaskFilters from '../components/TaskFilters.jsx'
import TaskForm from '../components/TaskForm.jsx'
import TaskItem from '../components/TaskItem.jsx'
import { useLoad } from '../hooks.js'
import { STATUSES } from '../taskStatus.js'

const NO_FILTERS = { search: '', status: '', priority: '' }

function TaskBoard({ projectId }) {
  const [filters, setFilters] = useState(NO_FILTERS)
  const load = useCallback(() => api.listTasks(projectId, filters), [projectId, filters])
  const { data: tasks, loading, error, reload } = useLoad(load)
  const filtered = Object.values(filters).some(Boolean)

  return (
    <>
      <h2>New task</h2>
      <TaskForm
        name="New task"
        submitLabel="Add task"
        onSubmit={async (values) => {
          await api.createTask(projectId, values)
          await reload()
        }}
      />
      <h2>Tasks</h2>
      <TaskFilters filters={filters} onChange={setFilters} />
      {error && <LoadError message={error} onRetry={reload} />}
      {loading && !tasks && <Loading />}
      {tasks?.length === 0 && (
        <p>{filtered ? 'No tasks match these filters.' : 'No tasks yet.'}</p>
      )}
      {tasks?.length > 0 && (
        <div className="board" aria-busy={loading}>
          {STATUSES.map(({ value, label }) => (
            <section key={value} aria-label={label}>
              <h2>{label}</h2>
              <ul className="list">
                {tasks
                  .filter((task) => task.status === value)
                  .map((task) => (
                    <TaskItem key={task.id} task={task} onChanged={reload} />
                  ))}
              </ul>
            </section>
          ))}
        </div>
      )}
    </>
  )
}

export default function ProjectTasks() {
  const { projectId } = useParams()
  const load = useCallback(() => api.getProject(projectId), [projectId])
  const { data: project, loading, error, reload } = useLoad(load)

  return (
    <main>
      <p><Link to="/projects">All projects</Link></p>
      {error && <LoadError message={error} onRetry={reload} />}
      {loading && !project && <Loading />}
      {project && (
        <>
          <h1>{project.name}</h1>
          <TaskBoard key={project.id} projectId={project.id} />
        </>
      )}
    </main>
  )
}
```

`frontend/src/styles.css`:

```css
:root {
  font-family: system-ui, sans-serif;
  line-height: 1.5;
  color: #1c2330;
  background: #f5f6f8;
}

* { box-sizing: border-box; }
body { margin: 0; }
main { max-width: 1000px; margin: 0 auto; padding: 1rem; }
main.narrow { max-width: 400px; }
h3, .card p { margin: 0 0 0.25rem; }
h3, .description, a, h1 { overflow-wrap: anywhere; }
.description { white-space: pre-wrap; }

label { display: grid; gap: 0.25rem; }
input, select, textarea, button { font: inherit; padding: 0.4rem 0.6rem; }
input, select, textarea { width: 100%; border: 1px solid #8a93a3; border-radius: 4px; }
button { cursor: pointer; border: 1px solid #2457b3; border-radius: 4px; background: #fff; color: #2457b3; }
button[type='submit'] { background: #2457b3; color: #fff; }
button:disabled { opacity: 0.6; cursor: not-allowed; }

.topbar { display: flex; justify-content: space-between; align-items: center; padding: 0.75rem 1rem; background: #fff; border-bottom: 1px solid #d5d9e0; }
.stack { display: grid; gap: 0.75rem; max-width: 400px; }
.row { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }
.list { display: grid; gap: 0.75rem; padding: 0; list-style: none; }
.card { padding: 0.75rem; background: #fff; border: 1px solid #d5d9e0; border-radius: 6px; }
.card.row { justify-content: space-between; }
.board { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 1rem; }
.muted { color: #566072; }
.error { color: #b3261e; }
```

- [ ] **Step 3: Install, build and run the check**

From `frontend/`: `npm install`, then `npm run build` (expected: succeeds).
Start the backend as in Task 1, then `npm run dev`.

Run: `node CHECKS/check_ui.mjs`
Expected: `all passed`. Also take one screenshot of the task board and look at it.

- [ ] **Step 4: Commit**

```bash
git add frontend
git commit -m "feat: add task tracker frontend"
```

---

### Task 3: README and final check

**Files:** create `README.md`.

- [ ] **Step 1: Write the README**

````markdown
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
````

- [ ] **Step 2: Follow the README from a fresh clone**

Clone the repo under `CHECKS`, run the README's commands there, and rerun
`check_api.py` and `check_ui.mjs` against that copy. Both must pass. Confirm
`git status --short` is empty in the project and that the servers are stopped.

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: add README with setup and exercises"
```
