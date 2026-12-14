"""Integration tests: profile update and password change against PostgreSQL."""
from sqlalchemy import select

from app.models import User
from app.security import verify_password
from tests.conftest import login_headers, register


def change_pw(client, headers, current="Secret123", new="NewPass456", confirm=None):
    return client.post("/users/me/change-password", headers=headers, json={
        "current_password": current, "new_password": new,
        "confirm_new_password": confirm if confirm is not None else new,
    })


# ---------- profile ----------

def test_update_username_and_email_persists(client, auth_headers, db_session):
    r = client.put("/users/me", json={"username": "alice2", "email": "Alice2@Example.com"},
                   headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["username"] == "alice2"
    assert r.json()["email"] == "alice2@example.com"

    user = db_session.scalar(select(User).where(User.id == 1))
    assert (user.username, user.email) == ("alice2", "alice2@example.com")

    # The same token still works, and /users/me shows the new data
    assert client.get("/users/me", headers=auth_headers).json()["username"] == "alice2"
    # Login works with the new email
    r = client.post("/login", json={"email": "alice2@example.com", "password": "Secret123"})
    assert r.status_code == 200


def test_patch_updates_only_given_field(client, auth_headers):
    r = client.patch("/users/me", json={"username": "only_name"}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["email"] == "alice@example.com"


def test_update_to_taken_username_or_email_returns_409(client, auth_headers):
    register(client, username="bob", email="bob@example.com")
    assert client.put("/users/me", json={"username": "bob"}, headers=auth_headers).status_code == 409
    assert client.put("/users/me", json={"email": "BOB@example.com"},
                      headers=auth_headers).status_code == 409
    assert client.get("/users/me", headers=auth_headers).json()["username"] == "alice"


def test_update_to_own_values_is_allowed(client, auth_headers):
    r = client.put("/users/me", json={"username": "alice", "email": "alice@example.com"},
                   headers=auth_headers)
    assert r.status_code == 200


def test_update_profile_invalid_data_returns_422(client, auth_headers):
    for body in [{}, {"username": "x"}, {"email": "nope"}, {"username": "bad name"}]:
        assert client.put("/users/me", json=body, headers=auth_headers).status_code == 422


def test_profile_routes_require_auth(client):
    assert client.put("/users/me", json={"username": "zzz"}).status_code == 401
    assert change_pw(client, {}).status_code == 401


# ---------- password ----------

def test_change_password_updates_hash_and_login(client, auth_headers, db_session):
    old_hash = db_session.scalar(select(User.password_hash).where(User.id == 1))

    r = change_pw(client, auth_headers)
    assert r.status_code == 200
    assert "Password changed" in r.json()["message"]

    db_session.expire_all()
    new_hash = db_session.scalar(select(User.password_hash).where(User.id == 1))
    assert new_hash != old_hash and new_hash.startswith("$2")
    assert verify_password("NewPass456", new_hash)

    # Old password no longer works; new one does
    assert client.post("/login", json={"email": "alice@example.com",
                                       "password": "Secret123"}).status_code == 401
    assert client.post("/login", json={"email": "alice@example.com",
                                       "password": "NewPass456"}).status_code == 200


def test_change_password_wrong_current_returns_400(client, auth_headers, db_session):
    r = change_pw(client, auth_headers, current="WrongPass1")
    assert r.status_code == 400
    assert r.json()["detail"] == "Current password is incorrect"
    # Unchanged
    assert login_headers(client, "alice", "Secret123")


def test_change_password_validation_errors_return_422(client, auth_headers):
    assert change_pw(client, auth_headers, new="short1").status_code == 422
    assert change_pw(client, auth_headers, new="NewPass456", confirm="Other456").status_code == 422
    assert change_pw(client, auth_headers, new="Secret123").status_code == 422


def test_change_password_only_affects_current_user(client, auth_headers):
    register(client, username="bob", email="bob@example.com", password="BobPass123")
    assert change_pw(client, auth_headers).status_code == 200
    assert client.post("/login", json={"email": "bob@example.com",
                                       "password": "BobPass123"}).status_code == 200
