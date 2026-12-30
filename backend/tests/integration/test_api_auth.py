TEST_EMAIL = "test@example.com"
TEST_PASSWORD = "testpassword"


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_auth_register(client):
    response = client.post(
        "/auth/register", json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
    )

    assert response.status_code == 201
    assert response.json()["email"] == TEST_EMAIL
    assert TEST_PASSWORD not in response.text
    assert "password_hash" not in response.json()


def test_register_duplicate_email_returns_409(client, registered_user):
    response = client.post(
        "/auth/register", json={**registered_user, "password": "different-password"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email is already registered"


def test_login_returns_token(client, registered_user):
    response = client.post("/auth/login", json=registered_user)

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password_returns_401(client, registered_user):
    response = client.post(
        "/auth/login", json={**registered_user, "password": "wrong-password"}
    )

    assert response.status_code == 401


def test_login_ignores_email_case(client, registered_user):
    response = client.post(
        "/auth/login",
        json={**registered_user, "email": registered_user["email"].upper()},
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_errors_do_not_reveal_if_email_exists(client, registered_user):
    wrong_password = client.post(
        "/auth/login", json={**registered_user, "password": "wrong-password"}
    )
    unknown_email = client.post(
        "/auth/login", json={**registered_user, "email": "nobody@example.com"}
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
