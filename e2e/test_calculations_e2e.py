"""Playwright E2E tests for calculation BREAD on the dashboard."""
import re
import uuid

import pytest
from playwright.sync_api import Page, expect

PASSWORD = "Secret123"


# ---------------- helpers ----------------

def new_user(page: Page) -> dict:
    """Register a fresh user through the API and return its token + headers."""
    email = f"calc_{uuid.uuid4().hex[:10]}@example.com"
    r = page.request.post("/register", data={"email": email, "password": PASSWORD})
    assert r.status == 201, r.text()
    token = r.json()["access_token"]
    return {"email": email, "token": token, "headers": {"Authorization": f"Bearer {token}"}}


def open_dashboard(page: Page, user: dict) -> None:
    """Store the JWT the same way login.js does, then open the dashboard."""
    page.goto("/login")
    page.evaluate("t => localStorage.setItem('access_token', t)", user["token"])
    page.goto("/dashboard")
    expect(page.locator("#welcome")).to_contain_text("Welcome")


def api_create(page: Page, user: dict, type_: str, a: float, b: float) -> dict:
    r = page.request.post("/calculations", data={"type": type_, "a": a, "b": b},
                          headers=user["headers"])
    assert r.status == 201, r.text()
    return r.json()


def api_get(page: Page, user: dict, calc_id: int):
    return page.request.get(f"/calculations/{calc_id}", headers=user["headers"])


def fill_add_form(page: Page, a: str, type_: str, b: str) -> None:
    page.fill("#add-a", a)
    if type_:
        page.select_option("#add-type", type_)
    page.fill("#add-b", b)


def rows(page: Page):
    return page.locator("#calc-rows tr")


def row(page: Page, calc_id: int):
    return page.get_by_test_id(f"calc-row-{calc_id}")


def message(page: Page):
    return page.get_by_test_id("message")


def track_posts(page: Page) -> list:
    sent = []
    page.on("request", lambda req: sent.append(req.url)
            if req.method in ("POST", "PUT", "PATCH") and "/calculations" in req.url else None)
    return sent


@pytest.fixture
def user(page: Page) -> dict:
    return new_user(page)


# ================= Positive: Add =================

def test_add_calculation_shows_result_and_appears_in_list(page: Page, user):
    open_dashboard(page, user)
    expect(page.get_by_test_id("empty-state")).to_be_visible()

    fill_add_form(page, "10", "add", "5")
    expect(page.get_by_test_id("add-preview")).to_have_text("= 15")
    with page.expect_response(lambda r: r.url.endswith("/calculations")
                              and r.request.method == "POST") as resp:
        page.click("#add-submit")
    assert resp.value.status == 201
    calc_id = resp.value.json()["id"]

    expect(message(page)).to_have_class(re.compile(r"\bsuccess\b"))
    expect(message(page)).to_contain_text(f"Calculation #{calc_id} saved: 10 + 5 = 15")
    expect(rows(page)).to_have_count(1)
    expect(row(page, calc_id).locator(".col-expr")).to_have_text("10 + 5")
    expect(row(page, calc_id).locator(".col-result")).to_have_text("15")
    expect(page.get_by_test_id("calc-count")).to_have_text("1")
    expect(page.locator("#add-a")).to_have_value("")      # form reset

    # Saved in the database
    assert api_get(page, user, calc_id).json()["result"] == 15


@pytest.mark.parametrize(
    "a,type_,b,expr,result",
    [
        ("7", "subtract", "10", "7 − 10", "-3"),
        ("2.5", "multiply", "4", "2.5 × 4", "10"),
        ("1", "divide", "4", "1 ÷ 4", "0.25"),
        ("-3", "add", "-1.5", "-3 + (-1.5)", "-4.5"),
    ],
)
def test_add_each_operation_computes_correct_result(page: Page, user, a, type_, b, expr, result):
    open_dashboard(page, user)
    fill_add_form(page, a, type_, b)
    page.click("#add-submit")
    expect(message(page)).to_have_class(re.compile(r"\bsuccess\b"))
    first = rows(page).first
    expect(first.locator(".col-expr")).to_have_text(expr)
    expect(first.locator(".col-result")).to_have_text(result)


# ================= Positive: Browse =================

def test_browse_lists_all_of_my_calculations(page: Page, user):
    created = [
        api_create(page, user, "add", 1, 2),
        api_create(page, user, "multiply", 3, 4),
        api_create(page, user, "divide", 9, 3),
    ]
    open_dashboard(page, user)

    expect(rows(page)).to_have_count(3)
    expect(page.get_by_test_id("calc-count")).to_have_text("3")
    for calc, result in zip(created, ["3", "12", "3"]):
        expect(row(page, calc["id"]).locator(".col-result")).to_have_text(result)


# ================= Positive: Read =================

def test_read_calculation_with_view_button(page: Page, user):
    calc = api_create(page, user, "multiply", 6, 7)
    open_dashboard(page, user)

    page.get_by_test_id(f"view-{calc['id']}").click()
    details = page.get_by_test_id("calc-details")
    expect(details).to_be_visible()
    expect(page.locator("#detail-title")).to_have_text(f"Calculation #{calc['id']}: 6 × 7 = 42")
    expect(page.locator("#detail-type")).to_have_text("Multiply (×)")
    expect(page.locator("#detail-a")).to_have_text("6")
    expect(page.locator("#detail-b")).to_have_text("7")
    expect(page.locator("#detail-result")).to_have_text("42")

    page.click("#details-close")
    expect(details).to_be_hidden()


def test_read_calculation_by_id_lookup(page: Page, user):
    calc = api_create(page, user, "subtract", 100, 58)
    open_dashboard(page, user)

    page.fill("#read-id", str(calc["id"]))
    with page.expect_response(f"**/calculations/{calc['id']}") as resp:
        page.click("#read-submit")
    assert resp.value.status == 200
    expect(page.locator("#detail-id")).to_have_text(str(calc["id"]))
    expect(page.locator("#detail-result")).to_have_text("42")


# ================= Positive: Edit =================

def test_edit_calculation_updates_result_and_persists(page: Page, user):
    calc = api_create(page, user, "add", 2, 3)
    open_dashboard(page, user)

    page.get_by_test_id(f"edit-{calc['id']}").click()
    expect(page.locator("#edit-panel")).to_be_visible()
    expect(page.locator("#edit-title")).to_have_text(f"Edit calculation #{calc['id']}")
    expect(page.locator("#edit-a")).to_have_value("2")        # pre-filled
    expect(page.locator("#edit-type")).to_have_value("add")

    page.select_option("#edit-type", "multiply")
    page.fill("#edit-b", "10")
    expect(page.get_by_test_id("edit-preview")).to_have_text("= 20")
    with page.expect_response(lambda r: r.request.method == "PUT") as resp:
        page.click("#edit-submit")
    assert resp.value.status == 200

    expect(message(page)).to_contain_text(f"Calculation #{calc['id']} updated: 2 × 10 = 20")
    expect(page.locator("#edit-panel")).to_be_hidden()
    expect(row(page, calc["id"]).locator(".col-result")).to_have_text("20")

    # Persists after reload and in the database
    page.reload()
    expect(row(page, calc["id"]).locator(".col-expr")).to_have_text("2 × 10")
    data = api_get(page, user, calc["id"]).json()
    assert (data["type"], data["a"], data["b"], data["result"]) == ("multiply", 2, 10, 20)


def test_edit_cancel_keeps_original(page: Page, user):
    calc = api_create(page, user, "add", 1, 1)
    open_dashboard(page, user)
    page.get_by_test_id(f"edit-{calc['id']}").click()
    page.fill("#edit-a", "99")
    page.click("#edit-cancel")
    expect(page.locator("#edit-panel")).to_be_hidden()
    expect(row(page, calc["id"]).locator(".col-result")).to_have_text("2")
    assert api_get(page, user, calc["id"]).json()["a"] == 1


# ================= Positive: Delete =================

def test_delete_calculation_removes_only_that_one(page: Page, user):
    keep = api_create(page, user, "add", 1, 1)
    remove = api_create(page, user, "add", 2, 2)
    open_dashboard(page, user)
    expect(rows(page)).to_have_count(2)

    page.get_by_test_id(f"delete-{remove['id']}").click()
    expect(row(page, remove["id"])).to_contain_text(f"Delete #{remove['id']}?")
    with page.expect_response(lambda r: r.request.method == "DELETE") as resp:
        page.get_by_test_id(f"confirm-delete-{remove['id']}").click()
    assert resp.value.status == 204

    expect(message(page)).to_have_text(f"Calculation #{remove['id']} deleted.")
    expect(rows(page)).to_have_count(1)
    expect(row(page, remove["id"])).to_have_count(0)
    expect(row(page, keep["id"])).to_be_visible()
    expect(page.get_by_test_id("calc-count")).to_have_text("1")

    assert api_get(page, user, remove["id"]).status == 404
    assert api_get(page, user, keep["id"]).status == 200


def test_delete_cancel_keeps_calculation(page: Page, user):
    calc = api_create(page, user, "add", 4, 4)
    open_dashboard(page, user)
    page.get_by_test_id(f"delete-{calc['id']}").click()
    page.get_by_test_id(f"cancel-delete-{calc['id']}").click()
    expect(page.get_by_test_id(f"delete-{calc['id']}")).to_be_visible()
    assert api_get(page, user, calc["id"]).status == 200


# ================= Negative: invalid input =================

@pytest.mark.parametrize(
    "a,type_,b,field,error",
    [
        ("abc", "add", "5", "add-a-error", "Enter a valid number."),
        ("10", "add", "5x", "add-b-error", "Enter a valid number."),
        ("", "add", "5", "add-a-error", "This field is required."),
        ("10", "", "5", "add-type-error", "Choose a valid operation."),
        ("10", "divide", "0", "add-b-error", "Cannot divide by zero."),
        ("1e308", "multiply", "10", "add-b-error", "Result is too large."),
    ],
)
def test_add_with_invalid_input_shows_error_and_sends_nothing(page: Page, user, a, type_, b,
                                                              field, error):
    open_dashboard(page, user)
    sent = track_posts(page)

    fill_add_form(page, a, type_, b)
    page.click("#add-submit")

    expect(page.get_by_test_id(field)).to_have_text(error)
    expect(message(page)).to_have_text("Please fix the errors in the form.")
    expect(page.get_by_test_id("empty-state")).to_be_visible()
    assert sent == []


def test_add_with_tampered_operation_is_rejected(page: Page, user):
    open_dashboard(page, user)
    sent = track_posts(page)
    # Inject an operation the UI does not offer
    page.evaluate("""() => {
        const sel = document.getElementById('add-type');
        sel.add(new Option('Power', 'power'));
        sel.value = 'power';
    }""")
    page.fill("#add-a", "2")
    page.fill("#add-b", "3")
    page.click("#add-submit")
    expect(page.get_by_test_id("add-type-error")).to_have_text("Choose a valid operation.")
    assert sent == []

    # The server rejects it too
    r = page.request.post("/calculations", data={"type": "power", "a": 2, "b": 3},
                          headers=user["headers"])
    assert r.status == 422


def test_edit_with_invalid_input_shows_error_and_keeps_data(page: Page, user):
    calc = api_create(page, user, "divide", 10, 2)
    open_dashboard(page, user)
    sent = track_posts(page)

    page.get_by_test_id(f"edit-{calc['id']}").click()
    page.fill("#edit-b", "0")
    page.click("#edit-submit")
    expect(page.get_by_test_id("edit-b-error")).to_have_text("Cannot divide by zero.")

    page.fill("#edit-b", "two")
    page.click("#edit-submit")
    expect(page.get_by_test_id("edit-b-error")).to_have_text("Enter a valid number.")

    assert sent == []
    expect(row(page, calc["id"]).locator(".col-result")).to_have_text("5")
    assert api_get(page, user, calc["id"]).json()["result"] == 5


def test_read_lookup_with_invalid_id_shows_error(page: Page, user):
    open_dashboard(page, user)
    page.fill("#read-id", "abc")
    page.click("#read-submit")
    expect(page.get_by_test_id("read-id-error")).to_have_text("Enter a whole number greater than 0.")
    expect(page.get_by_test_id("calc-details")).to_be_hidden()


def test_read_lookup_of_missing_calculation_shows_not_found(page: Page, user):
    open_dashboard(page, user)
    page.fill("#read-id", "999999")
    with page.expect_response("**/calculations/999999") as resp:
        page.click("#read-submit")
    assert resp.value.status == 404
    expect(message(page)).to_have_text("Calculation #999999 not found.")
    expect(page.get_by_test_id("calc-details")).to_be_hidden()


# ================= Negative: unauthorized access =================

def test_dashboard_without_token_redirects_to_login(page: Page):
    page.goto("/dashboard")
    expect(page).to_have_url(re.compile(r"/login$"))


def test_invalid_token_logs_user_out(page: Page):
    page.goto("/login")
    page.evaluate("() => localStorage.setItem('access_token', 'not-a-real-token')")
    page.goto("/dashboard")
    expect(page).to_have_url(re.compile(r"/login\?expired=1$"))
    expect(message(page)).to_have_text("Your session has expired. Please log in again.")
    assert page.evaluate("() => localStorage.getItem('access_token')") is None


def test_api_requires_token(page: Page):
    assert page.request.get("/calculations").status == 401
    r = page.request.post("/calculations", data={"type": "add", "a": 1, "b": 2})
    assert r.status == 401


def test_cannot_see_or_change_another_users_calculation(page: Page):
    alice = new_user(page)
    secret = api_create(page, alice, "add", 40, 2)

    bob = new_user(page)
    open_dashboard(page, bob)
    expect(page.get_by_test_id("empty-state")).to_be_visible()   # Alice's row not listed

    page.fill("#read-id", str(secret["id"]))
    page.click("#read-submit")
    expect(message(page)).to_have_text(f"Calculation #{secret['id']} not found.")

    assert page.request.put(f"/calculations/{secret['id']}", data={"a": 0},
                            headers=bob["headers"]).status == 404
    assert page.request.delete(f"/calculations/{secret['id']}",
                               headers=bob["headers"]).status == 404
    assert api_get(page, alice, secret["id"]).json()["result"] == 42


# ================= Negative: error responses =================

def test_editing_a_calculation_deleted_elsewhere_shows_error(page: Page, user):
    calc = api_create(page, user, "add", 5, 5)
    open_dashboard(page, user)
    page.get_by_test_id(f"edit-{calc['id']}").click()

    # Deleted in another tab / by another client
    page.request.delete(f"/calculations/{calc['id']}", headers=user["headers"])

    page.fill("#edit-a", "6")
    with page.expect_response(lambda r: r.request.method == "PUT") as resp:
        page.click("#edit-submit")
    assert resp.value.status == 404
    expect(message(page)).to_have_text(f"Calculation #{calc['id']} no longer exists.")
    expect(page.get_by_test_id("empty-state")).to_be_visible()   # list refreshed


def test_server_error_is_shown_to_user(page: Page, user):
    open_dashboard(page, user)
    page.route("**/calculations", lambda route: route.fulfill(
        status=500, json={"detail": "Database unavailable"})
        if route.request.method == "POST" else route.continue_())

    fill_add_form(page, "1", "add", "1")
    page.click("#add-submit")
    expect(message(page)).to_have_class(re.compile(r"\berror\b"))
    expect(message(page)).to_have_text("Database unavailable")


def test_network_failure_is_shown_to_user(page: Page, user):
    open_dashboard(page, user)
    page.route("**/calculations", lambda route: route.abort()
               if route.request.method == "POST" else route.continue_())

    fill_add_form(page, "1", "add", "1")
    page.click("#add-submit")
    expect(message(page)).to_have_text("Could not reach the server. Please try again.")
