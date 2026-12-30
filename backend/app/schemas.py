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
