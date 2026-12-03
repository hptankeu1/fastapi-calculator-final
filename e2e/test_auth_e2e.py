"""Playwright end-to-end tests for the register and login pages."""
import re
import uuid

from playwright.sync_api import Page, expect

PASSWORD = "Secret123"


def unique_email() -> str:
    return f"e2e_{uuid.uuid4().hex[:10]}@example.com"


def stored_token(page: Page):
    return page.evaluate("() => localStorage.getItem('access_token')")


def register_via_api(page: Page, email: str, password: str = PASSWORD) -> None:
    r = page.request.post("/register", data={"email": email, "password": password})
    assert r.status == 201, r.text()


# ---------------- Positive ----------------

def test_register_with_valid_data_shows_success(page: Page):
    page.goto("/register")
    page.fill("#email", unique_email())
    page.fill("#password", PASSWORD)
    page.fill("#confirm-password", PASSWORD)

    with page.expect_response("**/register") as resp_info:
        page.click("#submit")
    assert resp_info.value.status == 201

    message = page.get_by_test_id("message")
    expect(message).to_have_class(re.compile(r"\bsuccess\b"))
    expect(message).to_contain_text("Registration successful")
    assert stored_token(page)

    # Redirected to the dashboard, which uses the token for /users/me
    expect(page).to_have_url(re.compile(r"/dashboard$"))
    expect(page.locator("#welcome")).to_contain_text("Welcome")


def test_login_with_correct_credentials_stores_token(page: Page):
    email = unique_email()
    register_via_api(page, email)

    page.goto("/login")
    page.fill("#email", email)
    page.fill("#password", PASSWORD)

    with page.expect_response("**/login") as resp_info:
        page.click("#submit")
    assert resp_info.value.status == 200

    message = page.get_by_test_id("message")
    expect(message).to_have_class(re.compile(r"\bsuccess\b"))
    expect(message).to_contain_text("Login successful")
    assert stored_token(page)

    expect(page).to_have_url(re.compile(r"/dashboard$"))
    expect(page.locator("#profile-email")).to_have_text(email)


# ---------------- Negative ----------------

def test_register_with_short_password_shows_error(page: Page):
    requests = []
    page.on("request", lambda req: requests.append(req) if req.method == "POST" else None)

    page.goto("/register")
    page.fill("#email", unique_email())
    page.fill("#password", "abc1")
    page.fill("#confirm-password", "abc1")
    page.click("#submit")

    expect(page.get_by_test_id("password-error")).to_contain_text("at least 8 characters")
    expect(page.get_by_test_id("message")).to_have_class(re.compile(r"\berror\b"))
    expect(page).to_have_url(re.compile(r"/register$"))
    assert requests == []            # blocked on the client, never sent
    assert stored_token(page) is None


def test_login_with_wrong_password_shows_invalid_credentials(page: Page):
    email = unique_email()
    register_via_api(page, email)

    page.goto("/login")
    page.fill("#email", email)
    page.fill("#password", "WrongPass1")

    with page.expect_response("**/login") as resp_info:
        page.click("#submit")
    assert resp_info.value.status == 401

    message = page.get_by_test_id("message")
    expect(message).to_have_class(re.compile(r"\berror\b"))
    expect(message).to_have_text("Invalid email or password.")
    expect(page).to_have_url(re.compile(r"/login$"))
    assert stored_token(page) is None


# ---------------- Extra negative cases ----------------

def test_register_with_invalid_email_shows_error(page: Page):
    page.goto("/register")
    page.fill("#email", "not-an-email")
    page.fill("#password", PASSWORD)
    page.fill("#confirm-password", PASSWORD)
    page.click("#submit")
    expect(page.get_by_test_id("email-error")).to_have_text("Enter a valid email address.")


def test_register_with_mismatched_passwords_shows_error(page: Page):
    page.goto("/register")
    page.fill("#email", unique_email())
    page.fill("#password", PASSWORD)
    page.fill("#confirm-password", "Different1")
    page.click("#submit")
    expect(page.get_by_test_id("confirm-password-error")).to_have_text("Passwords do not match.")


def test_register_duplicate_email_shows_server_error(page: Page):
    email = unique_email()
    register_via_api(page, email)

    page.goto("/register")
    page.fill("#email", email)
    page.fill("#password", PASSWORD)
    page.fill("#confirm-password", PASSWORD)
    with page.expect_response("**/register") as resp_info:
        page.click("#submit")
    assert resp_info.value.status == 409
    expect(page.get_by_test_id("message")).to_contain_text("already exists")


def test_login_with_empty_fields_shows_errors(page: Page):
    page.goto("/login")
    page.click("#submit")
    expect(page.get_by_test_id("email-error")).to_have_text("Email is required.")
    expect(page.get_by_test_id("password-error")).to_have_text("Password is required.")


def test_dashboard_without_token_redirects_to_login(page: Page):
    page.goto("/dashboard")
    expect(page).to_have_url(re.compile(r"/login$"))


def test_logout_clears_token(page: Page):
    email = unique_email()
    register_via_api(page, email)
    page.goto("/login")
    page.fill("#email", email)
    page.fill("#password", PASSWORD)
    page.click("#submit")
    expect(page).to_have_url(re.compile(r"/dashboard$"))

    page.click("#logout")
    expect(page).to_have_url(re.compile(r"/login$"))
    assert stored_token(page) is None
