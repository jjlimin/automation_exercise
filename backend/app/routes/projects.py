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
