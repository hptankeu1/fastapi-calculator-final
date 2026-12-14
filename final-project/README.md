# FastAPI Calculator — Final Project: User Profile & Password Change

![CI/CD](https://github.com/hptankeu1/fastapi-calculator-final/actions/workflows/ci.yml/badge.svg)

A full-stack FastAPI + PostgreSQL application with JWT authentication and calculation BREAD. The final project adds a **User Profile & Password Change** feature: logged-in users can update their username and email, and change their password. New passwords are hashed with bcrypt. The feature has unit, integration and Playwright E2E tests. GitHub Actions runs all of them, then builds and pushes the Docker image.

**Docker Hub:** https://hub.docker.com/r/htankeu/fastapi-calculator-final

```bash
docker pull htankeu/fastapi-calculator-final:latest
```

## New feature: profile and password change

| Layer | What was added |
|---|---|
| **Pydantic schemas** | `UserProfileUpdate`: username and/or email, with at least one required. `PasswordChange`: current password, a strong new password and a matching confirmation, and the new password must differ from the current one |
| **Logic** (`app/profile_service.py`) | `update_profile()` checks the username and email are unique. `apply_password_change()` verifies the current password and returns a new bcrypt hash |
| **Routes** | `PUT`/`PATCH /users/me` updates the profile. `POST /users/me/change-password` changes the password. `GET /profile` serves the page |
| **Front end** | `/profile` page with an *Account details* form and a *Change password* form. There's a **Profile** link on the dashboard |
| **Client-side validation** | Username format, email format, password length and strength, matching confirmation, and that the new password differs from the current one. Nothing is sent if the details are unchanged |
| **Flow** | After a password change, the token is cleared and the user is sent to `/login` with "Password updated. Log in with your new password." |

| Request | Response |
|---|---|
| `PUT /users/me` with valid data | 200, returns the updated user |
| `PUT /users/me` with a username or email that's taken | 409 |
| `PUT /users/me` with an invalid or empty body | 422 |
| `POST /users/me/change-password` succeeds | 200, `{"message": "Password changed successfully. Please log in again."}` |
| `POST /users/me/change-password` with the wrong current password | 400 |
| `POST /users/me/change-password` with a weak, mismatched or unchanged password | 422 |
| Either route with no token or an invalid token | 401 |

The feature uses the existing `users` columns (`username`, `email`, `password_hash`), so **no database migration is needed**.

## Other features (earlier modules)

- `POST /register` and `POST /login` return a JWT, which is stored in `localStorage`.
- Calculation BREAD on `/dashboard`: add, browse, view, edit and delete. Each user only sees their own calculations.
- Validation on the client (JavaScript) and on the server (Pydantic).

## Run the application

```bash
docker compose up --build
```

1. Open http://localhost:8000/register and create an account.
2. On the dashboard, click **Profile** to update your details or change your password.
3. API docs are at http://localhost:8000/docs.

If an older project's containers are still running, stop that stack first with `docker compose stop` in its folder. Otherwise ports 8000, 5432 and 5050 will clash.

To run without Docker:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/fastapi_db
uvicorn app.main:app --reload
```

## Run the tests locally

One-time setup:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
playwright install --with-deps chromium
docker compose up -d db
```

| Command | What it runs |
|---|---|
| `pytest tests/test_profile_unit.py` | **Unit tests** for the profile and password logic and schemas (no database) |
| `pytest tests/test_profile.py` | **Integration tests**: profile and password routes against PostgreSQL |
| `pytest tests` | All unit and integration tests |
| `pytest e2e/test_profile_e2e.py -v` | **E2E tests** for the profile feature (Playwright) |
| `pytest e2e -v` | All E2E tests: auth, calculations and profile |
| `pytest e2e -v --headed --slowmo 400` | Watch the browser while the tests run |

### Profile feature test coverage

**Unit** (`tests/test_profile_unit.py`)
- A new bcrypt hash is created and verified.
- A wrong current password is rejected.
- The schemas reject:
  - a short password
  - a password with no digit
  - a mismatched confirmation
  - a new password equal to the current one
  - an empty update
  - an invalid username or email

**Integration** (`tests/test_profile.py`)
- A username or email update is **persisted in the database**, and login works with the new email.
- `PATCH` changes only the given field.
- A taken username or email returns 409. Invalid data returns 422. A missing token returns 401.
- Password change:
  - The hash in the database changes.
  - The **old password fails and the new one works**.
  - A wrong current password returns 400 and changes nothing.
  - Other users aren't affected.

**E2E** (`e2e/test_profile_e2e.py`)
- **Full flow:** log in, go to the profile, change the password, get redirected to the login page, see the old password rejected, then log in with the new password and reach the dashboard.
- **Profile update:** the change persists after a reload, the dashboard shows the new username, and login works with the new email.
- **Negative cases:**
  - A wrong current password shows a server 400 error.
  - Client-side validation blocks the request for a short password, a mismatch, the same password or a missing current password.
  - An invalid username or email is blocked.
  - Unchanged details show an "unchanged" message.
  - A taken username shows a 409 message.
  - Opening `/profile` without a token, or with an invalid token, redirects to the login page.

## CI/CD

`.github/workflows/ci.yml` runs on every push and pull request to `main`:

1. **test**: starts Postgres, runs `pytest tests` (unit and integration), starts the server and runs `pytest e2e` (Playwright).
2. **build-and-push**: runs only if all tests pass, on pushes to `main`. It builds the image, smoke-tests it, and pushes `htankeu/fastapi-calculator-final:latest` and `:<commit-sha>` to Docker Hub.

Required repository secrets: `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`.

## Project structure

```
app/
  profile_service.py        # NEW: profile update + password change logic
  routers/users.py          # /register, /login, /users/me (GET/PUT/PATCH), /users/me/change-password
  routers/calculations.py   # calculation BREAD
  routers/pages.py          # /register, /login, /dashboard, /profile
  schemas/user.py           # + UserProfileUpdate, PasswordChange
  static/profile.html       # NEW
  static/js/profile.js      # NEW
tests/
  test_profile_unit.py      # NEW unit tests
  test_profile.py           # NEW integration tests
e2e/
  test_profile_e2e.py       # NEW Playwright tests
.github/workflows/ci.yml
docs/REFLECTION.md
```
