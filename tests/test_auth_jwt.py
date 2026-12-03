"""Integration tests for the JWT routes POST /register and POST /login, and the HTML pages."""
from sqlalchemy import select

from app.models import User
from app.security import decode_access_token


def test_register_returns_jwt_and_stores_hashed_password(client, db_session):
    r = client.post("/register", json={"email": "Carol@Example.com", "password": "Secret123"})
    assert r.status_code == 201
    body = r.json()
    assert body["token_type"] == "bearer"
    assert decode_access_token(body["access_token"]) == body["user"]["id"]
    # Username derived from the email; email normalised to lower case
    assert body["user"]["username"] == "carol"
    assert body["user"]["email"] == "carol@example.com"

    user = db_session.scalar(select(User).where(User.email == "carol@example.com"))
    assert user is not None and user.password_hash.startswith("$2")
    assert user.password_hash != "Secret123"


def test_register_derived_username_is_unique(client):
    client.post("/register", json={"email": "sam@a.com", "password": "Secret123"})
    r = client.post("/register", json={"email": "sam@b.com", "password": "Secret123"})
    assert r.status_code == 201
    assert r.json()["user"]["username"] == "sam2"


def test_register_duplicate_email_returns_409(client):
    client.post("/register", json={"email": "dup@example.com", "password": "Secret123"})
    r = client.post("/register", json={"email": "DUP@example.com", "password": "Other1234"})
    assert r.status_code == 409


def test_register_short_password_returns_422(client):
    r = client.post("/register", json={"email": "x@example.com", "password": "abc1"})
    assert r.status_code == 422


def test_login_with_email_key_returns_jwt(client):
    client.post("/register", json={"email": "dan@example.com", "password": "Secret123"})
    r = client.post("/login", json={"email": "dan@example.com", "password": "Secret123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["email"] == "dan@example.com"


def test_login_wrong_password_returns_401(client):
    client.post("/register", json={"email": "eve@example.com", "password": "Secret123"})
    r = client.post("/login", json={"email": "eve@example.com", "password": "Wrong1234"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid email or password"


def test_login_missing_fields_returns_422(client):
    assert client.post("/login", json={"password": "Secret123"}).status_code == 422


def test_pages_are_served(client):
    for path, marker in [("/register", "register-form"), ("/login", "login-form"),
                         ("/dashboard", "logout")]:
        r = client.get(path)
        assert r.status_code == 200
        assert "text/html" in r.headers["content-type"]
        assert marker in r.text
    assert client.get("/static/js/auth.js").status_code == 200
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/login"
