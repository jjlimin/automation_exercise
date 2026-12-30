def test_get_projects_no_user_logged_in(client):
    response = client.get("/projects")
    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}

def test_logged_in_user_creates_project(logged_in_client):
    response = logged_in_client.post("/projects", json={"name": "new project"})
    assert response.status_code == 201

def test_new_project_appears_in_list(logged_in_client):
    created = logged_in_client.post("/projects", json={"name": "new project"}).json()
    response = logged_in_client.get("/projects")
    assert response.status_code == 200
    assert response.json() == [created]

