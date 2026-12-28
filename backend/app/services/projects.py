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
