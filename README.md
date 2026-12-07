# FastAPI Calculator: JWT Auth + Calculation BREAD

![CI/CD](https://github.com/hptankeu1/fastapi-calculators/actions/workflows/ci.yml/badge.svg)

A full-stack FastAPI app. Users register and log in with JWT authentication, then use a dashboard to **Browse, Read, Edit, Add and Delete** their own calculations. Data is stored in PostgreSQL through SQLAlchemy and validated with Pydantic on the server and with JavaScript in the browser. Pytest integration tests and Playwright E2E tests run in GitHub Actions on every commit, and passing builds are pushed to Docker Hub.

**Docker Hub:** https://hub.docker.com/r/htankeu/fastapi-calculator

```bash
docker pull htankeu/fastapi-calculator:latest
```

## Features

| BREAD | API | Front end (`/dashboard`) |
|---|---|---|
| **Browse** | `GET /calculations` | A table of all *your* calculations, with a count |
| **Read** | `GET /calculations/{id}` | A row's **View** button, or the *Look up a calculation* form |
| **Edit** | `PUT` / `PATCH /calculations/{id}` | A row's **Edit** button opens a pre-filled form with a live preview of the result |
| **Add** | `POST /calculations` | The *New calculation* form (number, operation, number) |
| **Delete** | `DELETE /calculations/{id}` | A row's **Delete** button, with an inline confirmation |

- **Operations:** add, subtract, multiply and divide. The result is always computed on the server.
- **Client-side validation:**
  - Numbers must be numeric; a value like `abc` is rejected before anything is sent.
  - All fields are required.
  - The operation must be one of the four valid types.
  - Dividing by zero is blocked, and so is a result that is too large.
- **Server-side validation** (Pydantic):
  - An invalid type, a non-numeric value, `inf`/`nan`, dividing by zero or an out-of-range result returns 422.
  - Another user's calculation, or a missing one, returns 404.
  - A missing or invalid token returns 401.
- **Auth:**
  - `POST /register` and `POST /login` return a JWT, which is stored in `localStorage`.
  - Every calculation request sends `Authorization: Bearer <token>`.
  - An expired or invalid token sends the user back to the login page with a message.

## Run the application

```bash
docker compose up --build
```

1. Open http://localhost:8000/register and create an account. You're taken to the dashboard.
2. On the dashboard, add, view, edit and delete calculations.
3. API docs are at http://localhost:8000/docs.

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
| `pytest tests` | Integration and unit tests (API and database) |
| `pytest e2e -v` | All Playwright E2E tests (starts its own server) |
| `pytest e2e/test_calculations_e2e.py -v` | Only the calculation BREAD E2E tests |
| `pytest e2e -v --headed --slowmo 400` | Watch the browser while the tests run |
| `BASE_URL=http://localhost:8000 pytest e2e` | Run the E2E tests against a server that's already running |

### E2E coverage (`e2e/test_calculations_e2e.py`)

**Positive**
- **Add:** each operation saves, shows a success message, appears in the list and is stored in the database.
- **Browse:** every calculation the user owns is listed, with the correct results and count.
- **Read:** works from the View button and from the ID lookup, and shows every detail.
- **Edit:**
  - The form is pre-filled, shows a live preview, and the change is saved.
  - The change **persists after a page reload** and in the database.
  - Cancel keeps the original values.
- **Delete:** the confirmation removes only that calculation. Others remain, and the deleted one returns 404. Cancel keeps the calculation.

**Negative**
- **Invalid input:**
  - Non-numeric values, empty fields and a missing operation are rejected.
  - Dividing by zero and a result that is too large are rejected.
  - An operation injected into the page is rejected, and **no request is sent**.
- **Invalid edits** show an error and leave the stored data unchanged.
- **Lookups:** an invalid ID shows an error, and a missing ID shows a "not found" message.
- **Unauthorized access:**
  - Opening the dashboard without a token redirects to the login page.
  - An invalid token logs the user out.
  - The API returns 401 without a token.
  - User B can't see, edit or delete user A's calculations.
- **Error responses:**
  - Editing a calculation that was deleted elsewhere returns 404, which is shown in the page.
  - A server error (500) and a network failure are both shown to the user.

## CI/CD

`.github/workflows/ci.yml` runs on every push and pull request to `main`:

1. **test**: starts Postgres, runs `pytest tests`, starts the server and runs `pytest e2e` with Playwright and Chromium.
2. **build-and-push**: runs only if all tests pass, on pushes to `main`. It builds the image, smoke-tests it, and pushes `htankeu/fastapi-calculator:latest` and `:<commit-sha>` to Docker Hub.

Required repository secrets: `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`.

## Project structure

```
app/
  routers/calculations.py   # BREAD endpoints (scoped to the logged-in user)
  routers/users.py          # /register, /login (JWT), /users/*
  routers/pages.py          # HTML pages
  models/ schemas/ calculator.py security.py dependencies.py database.py
  static/
    dashboard.html          # BREAD UI
    js/calculations.js      # validation + API client
    js/dashboard.js         # UI logic
    js/auth.js login.js register.js
    css/style.css
tests/                      # pytest integration/unit tests
e2e/                        # Playwright E2E tests (auth + calculations)
.github/workflows/ci.yml
docs/REFLECTION.md
```
