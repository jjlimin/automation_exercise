from uuid import uuid4

from playwright.sync_api import Page, expect

def test_login_with_wrong_password_show_error(page: Page):

    email = f"user-{uuid4()}@example.com"
    password = "testpassword"

    page.goto("/login")

    page.get_by_label("Email").fill("test@example.com")
    page.get_by_label("Password").fill("testpassword1")
    page.get_by_role("button", name="Log in").click()

    expect(page.get_by_role("alert")).to_have_text("Wrong email or password")

def test_register_then_login(page: Page):

    email = f"user-{uuid4()}@example.com"
    password = "testpassword"

    page.goto("/register")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Register").click()

    expect(page.get_by_role("status")).to_have_text("Account created. You can log in now.")

    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Log in").click()

    expect(page).to_have_url("/projects")