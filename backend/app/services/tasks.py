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
