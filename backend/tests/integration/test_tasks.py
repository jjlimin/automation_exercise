def test_add_task(logged_in_client, create_project):
    project_id = create_project(logged_in_client)
    task_data = {"title": "New Task", "description": "Task description"}
    response = logged_in_client.post(f"/projects/{project_id}/tasks", json=task_data)
    assert response.status_code == 201
    task = response.json()
    assert task["title"] == task_data["title"]
    assert task["description"] == task_data["description"]
    assert task["status"] == "todo"
    assert task["priority"] == "medium"


def test_update_task_changes_all_sent_fields(logged_in_client, create_project, create_task):
    project_id = create_project(logged_in_client)
    task = create_task(logged_in_client, project_id)
    changes = {
        "title": "Updated Task",
        "description": "Updated description",
        "status": "in_progress",
        "priority": "high",
    }

    response = logged_in_client.patch(f"/tasks/{task['id']}", json=changes)

    assert response.status_code == 200
    assert response.json() == {**task, **changes}


def test_disallowed_move_returns_409_and_saves_nothing(logged_in_client, create_project, create_task):
    project_id = create_project(logged_in_client)
    task = create_task(logged_in_client, project_id)

    response = logged_in_client.patch(
        f"/tasks/{task['id']}", json={"title": "Changed", "status": "done"}
    )

    assert response.status_code == 409
    assert logged_in_client.get(f"/tasks/{task['id']}").json() == task


def test_bob_cant_read_alice_tasks(login_as, create_project, create_task):
    alice = login_as("alice@example.com")
    bob = login_as("bob@example.com")
    project_id = create_project(alice)
    task = create_task(alice, project_id)

    response = bob.get(f"/tasks/{task['id']}")

    assert response.status_code == 404
