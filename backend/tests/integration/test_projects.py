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

def test_user_cannot_access_another_users_project(login_as):
    alice = login_as("alice@example.com")
    bob = login_as("bob@example.com")
    project = alice.post("/projects", json={"name": "new project"}).json()
    url = f"/projects/{project['id']}"

    assert bob.get(url).status_code == 404
    assert bob.delete(url).status_code == 404
    assert alice.get(url).status_code == 200
