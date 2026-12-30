from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import Conflict, NotFound
from app.models import Project, Task, User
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
    try:
        db.commit()
    except IntegrityError:
        # The project was deleted after the ownership check.
        db.rollback()
        raise NotFound("Project not found") from None
    return task


def get_task(db: Session, user: User, task_id: int) -> Task:
    task = db.scalar(
        select(Task)
        .join(Task.project)
        .where(Task.id == task_id, Project.owner_id == user.id)
    )
    if task is None:
        raise NotFound("Task not found")
    return task


def update_task(db: Session, user: User, task_id: int, changes: dict) -> Task:
    while True:
        task = get_task(db, user, task_id)
        new_status = changes.get("status", task.status)
        if not can_move(task.status, new_status):
            raise Conflict(f"Cannot move task from {task.status} to {new_status}")
        if not changes:
            return task

        # Save only if the status is still the one just checked.
        result = db.execute(
            update(Task)
            .where(Task.id == task.id, Task.status == task.status)
            .values(**changes)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount == 1:
            db.refresh(task)
            db.commit()
            return task
        # Another request changed or deleted the task, so check again.
        db.rollback()


def delete_task(db: Session, user: User, task_id: int) -> None:
    db.delete(get_task(db, user, task_id))
    db.commit()
