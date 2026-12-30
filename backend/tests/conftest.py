import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import pytest
from fastapi.testclient import TestClient
# test client lets you send http req without starting real server

from app.database import Base, engine
from app.main import app

@pytest.fixture
def client():
    assert engine.url.database.endswith("test.db"), "Refusing to wipe a non-test database"
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    return TestClient(app)


@pytest.fixture
def registered_user(client):
    user = {"email": "test@example.com", "password": "testpassword"}
    response = client.post("/auth/register", json=user)
    assert response.status_code == 201
    return user

@pytest.fixture
def logged_in_client(client, registered_user):
    response = client.post("/auth/login", json=registered_user)
    token = response.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client

@pytest.fixture
def login_as(client):
    def _login_as(email):
        user = {"email": email, "password": "testpassword"}
        client.post("/auth/register", json=user)
        token = client.post("/auth/login", json=user).json()["access_token"]
        return TestClient(app, headers={"Authorization": f"Bearer {token}"})
    return _login_as

@pytest.fixture
def create_project():
    def _create_project(client, name="Test Project"):
        response = client.post("/projects", json={"name": name})
        assert response.status_code == 201
        return response.json()["id"]
    return _create_project

@pytest.fixture
def create_task():
    def _create_task(client, project_id, title="Test Task"):
        response = client.post(f"/projects/{project_id}/tasks", json={"title": title})
        assert response.status_code == 201
        return response.json()
    return _create_task
