"""Playwright E2E tests for the profile page and password change."""
import re
import uuid

from playwright.sync_api import Page, expect

PASSWORD = "Secret123"
NEW_PASSWORD = "NewPass456"


def new_user(page: Page, password: str = PASSWORD) -> dict:
    tag = uuid.uuid4().hex[:8]
    email = f"prof_{tag}@example.com"
    r = page.request.post("/register", data={"email": email, "password": password,
                                             "username": f"user_{tag}"})
    assert r.status == 201, r.text()
    return {"email": email, "username": f"user_{tag}"}


def ui_login(page: Page, email: str, password: str) -> None:
    page.goto("/login")
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("#submit")


def open_profile(page: Page, user: dict) -> None:
    ui_login(page, user["email"], PASSWORD)
    expect(page).to_have_url(re.compile(r"/dashboard$"))
    page.click("#profile-link")
    expect(page).to_have_url(re.compile(r"/profile$"))
    expect(page.locator("#username")).to_have_value(user["username"])


def message(page: Page):
    return page.get_by_test_id("message")


def track_profile_requests(page: Page) -> list:
    sent = []
    page.on("request", lambda req: sent.append(req.url)
            if req.method in ("PUT", "POST", "PATCH") and "/users/me" in req.url else None)
    return sent


# ================= Positive =================

def test_login_profile_change_password_relogin_flow(page: Page):
    user = new_user(page)
    open_profile(page, user)

    page.fill("#current-password", PASSWORD)
    page.fill("#new-password", NEW_PASSWORD)
    page.fill("#confirm-new-password", NEW_PASSWORD)
    with page.expect_response("**/users/me/change-password") as resp:
        page.click("#change-password")
    assert resp.value.status == 200

    expect(message(page)).to_have_text("Password changed successfully. Please log in again.")
    # Logged out and sent to the login page
    expect(page).to_have_url(re.compile(r"/login\?password_changed=1$"))
    expect(message(page)).to_have_text("Password updated. Log in with your new password.")
    assert page.evaluate("() => localStorage.getItem('access_token')") is None

    # Old password is rejected
    ui_login(page, user["email"], PASSWORD)
    expect(message(page)).to_have_text("Invalid email or password.")

    # New password works
    ui_login(page, user["email"], NEW_PASSWORD)
    expect(message(page)).to_contain_text("Login successful")
    expect(page).to_have_url(re.compile(r"/dashboard$"))
    expect(page.locator("#welcome")).to_have_text(f"Welcome, {user['username']}!")


def test_update_username_and_email_persists(page: Page):
    user = new_user(page)
    open_profile(page, user)
    new_name = user["username"] + "_x"
    new_email = "updated_" + user["email"]

    page.fill("#username", new_name)
    page.fill("#email", new_email)
    with page.expect_response(lambda r: r.url.endswith("/users/me")
                              and r.request.method == "PUT") as resp:
        page.click("#save-profile")
    assert resp.value.status == 200
    expect(message(page)).to_have_text("Profile updated successfully.")

    # Persists after reload
    page.reload()
    expect(page.locator("#username")).to_have_value(new_name)
    expect(page.locator("#email")).to_have_value(new_email)

    # Dashboard shows the new username; login works with the new email
    page.click("#back-to-dashboard")
    expect(page.locator("#welcome")).to_have_text(f"Welcome, {new_name}!")
    page.click("#logout")
    ui_login(page, new_email, PASSWORD)
    expect(page).to_have_url(re.compile(r"/dashboard$"))


# ================= Negative =================

def test_wrong_current_password_shows_error(page: Page):
    user = new_user(page)
    open_profile(page, user)

    page.fill("#current-password", "WrongPass1")
    page.fill("#new-password", NEW_PASSWORD)
    page.fill("#confirm-new-password", NEW_PASSWORD)
    with page.expect_response("**/users/me/change-password") as resp:
        page.click("#change-password")
    assert resp.value.status == 400

    expect(message(page)).to_have_class(re.compile(r"\berror\b"))
    expect(message(page)).to_have_text("Current password is incorrect")
    expect(page.get_by_test_id("current-password-error")).to_have_text(
        "Current password is incorrect.")
    expect(page).to_have_url(re.compile(r"/profile$"))   # still logged in

    # Password unchanged
    r = page.request.post("/login", data={"email": user["email"], "password": PASSWORD})
    assert r.status == 200


def test_password_client_validation_blocks_request(page: Page):
    user = new_user(page)
    open_profile(page, user)
    sent = track_profile_requests(page)

    # Too short
    page.fill("#current-password", PASSWORD)
    page.fill("#new-password", "abc1")
    page.fill("#confirm-new-password", "abc1")
    page.click("#change-password")
    expect(page.get_by_test_id("new-password-error")).to_contain_text("at least 8 characters")

    # Confirmation does not match
    page.fill("#new-password", NEW_PASSWORD)
    page.fill("#confirm-new-password", "Different99")
    page.click("#change-password")
    expect(page.get_by_test_id("confirm-new-password-error")).to_have_text("Passwords do not match.")

    # Same as current
    page.fill("#new-password", PASSWORD)
    page.fill("#confirm-new-password", PASSWORD)
    page.click("#change-password")
    expect(page.get_by_test_id("new-password-error")).to_have_text(
        "New password must be different from the current password.")

    # Current password missing
    page.fill("#current-password", "")
    page.click("#change-password")
    expect(page.get_by_test_id("current-password-error")).to_have_text(
        "Enter your current password.")

    assert sent == []


def test_profile_client_validation_blocks_request(page: Page):
    user = new_user(page)
    open_profile(page, user)
    sent = track_profile_requests(page)

    page.fill("#username", "x!")
    page.fill("#email", "not-an-email")
    page.click("#save-profile")
    expect(page.get_by_test_id("username-error")).to_have_text(
        "Username must be 3–50 letters, numbers or underscores.")
    expect(page.get_by_test_id("email-error")).to_have_text("Enter a valid email address.")
    assert sent == []


def test_unchanged_profile_sends_nothing(page: Page):
    user = new_user(page)
    open_profile(page, user)
    sent = track_profile_requests(page)
    page.click("#save-profile")
    expect(message(page)).to_have_text("Nothing to update: your details are unchanged.")
    assert sent == []


def test_taken_username_shows_conflict_error(page: Page):
    other = new_user(page)
    user = new_user(page)
    open_profile(page, user)

    page.fill("#username", other["username"])
    with page.expect_response(lambda r: r.url.endswith("/users/me")) as resp:
        page.click("#save-profile")
    assert resp.value.status == 409
    expect(message(page)).to_have_text("That username is already taken")

    page.reload()
    expect(page.locator("#username")).to_have_value(user["username"])   # unchanged


def test_profile_page_requires_login(page: Page):
    page.goto("/profile")
    expect(page).to_have_url(re.compile(r"/login$"))


def test_profile_page_with_invalid_token_logs_out(page: Page):
    page.goto("/login")
    page.evaluate("() => localStorage.setItem('access_token', 'bad-token')")
    page.goto("/profile")
    expect(page).to_have_url(re.compile(r"/login\?expired=1$"))
