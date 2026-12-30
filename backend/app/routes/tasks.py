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
