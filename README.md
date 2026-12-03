# FastAPI Calculator: JWT Auth + Front-End + Playwright E2E

![CI/CD](https://github.com/hptankeu1/fastapi-calculator/actions/workflows/ci.yml/badge.svg)

A FastAPI app with JWT registration and login, HTML/CSS/JS register and login pages, Playwright end-to-end tests, and a GitHub Actions pipeline. The pipeline tests every commit and pushes the Docker image to Docker Hub. It also includes the calculation BREAD API from Module 12; the calculation front-end comes in Module 14.

**Docker Hub:** https://hub.docker.com/r/htankeu/fastapi-calculator

```bash
docker pull htankeu/fastapi-calculator:latest
```

## Features

- **`POST /register`**: validates the data with Pydantic, rejects duplicates (409), hashes the password with bcrypt, stores the user and returns a JWT (201).
- **`POST /login`**: valid credentials return a JWT (200). Invalid credentials return **401 Unauthorized**.
- **Front-end pages**: `/register`, `/login` and `/dashboard`.
  - Client-side validation: email format, password of at least 8 characters with a letter and a number, and matching password confirmation.
  - The JWT is stored in `localStorage` under the `access_token` key.
  - The dashboard uses the token for an authenticated request (`GET /users/me` with `Authorization: Bearer <token>`).
- **Playwright E2E tests**: positive and negative register and login flows.
- **CI/CD**: integration tests, then a live server with Playwright, then the Docker image smoke test and push to Docker Hub.

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/register`, `/login`, `/dashboard` | Front-end pages (`/` redirects to `/login`) |
| POST | `/register` | `{"email", "password", "username"?}`. Returns `{access_token, token_type, user}`, status 201 |
| POST | `/login` | `{"email", "password"}`. Returns `{access_token, token_type, user}`, or 401 |
| GET | `/users/me` | Current user (Bearer token required) |
| POST | `/users/register`, `/users/login` | Module 12 API routes (still available) |
| GET/POST/PUT/PATCH/DELETE | `/calculations[/{id}]` | Calculation BREAD (Bearer token required) |

## Run the front end

```bash
docker compose up --build
```

Then open:

- http://localhost:8000/register: create an account
- http://localhost:8000/login: log in (you're redirected to the dashboard)
- http://localhost:8000/docs: Swagger / OpenAPI

To run without Docker, use any Postgres database:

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
docker compose up -d db          # Postgres on localhost:5432 (also creates fastapi_test_db)
```

**Integration tests (pytest + Postgres):**

```bash
pytest tests
```

**Playwright E2E tests.** These start their own uvicorn server against `fastapi_db`:

```bash
pytest e2e -v
pytest e2e -v --headed --slowmo 500   # watch the browser
```

To test a server that's already running (for example, `docker compose up`), pass its URL:

```bash
BASE_URL=http://localhost:8000 pytest e2e -v
```

### What the E2E tests check

| Test | Type | What it checks |
|---|---|---|
| `test_register_with_valid_data_shows_success` | Positive | Server returns 201, a success message appears, the token is saved to `localStorage` and the browser is redirected to the dashboard |
| `test_login_with_correct_credentials_stores_token` | Positive | Server returns 200, a success message appears, the token is saved and the dashboard shows the user's email |
| `test_register_with_short_password_shows_error` | Negative | The password field error appears and **no request is sent** to the server |
| `test_login_with_wrong_password_shows_invalid_credentials` | Negative | Server returns **401** and the page shows "Invalid email or password." |
| Extra tests | Negative | Invalid email, passwords that don't match, a duplicate email (409), empty login fields, the dashboard without a token, and logout clearing the token |

## CI/CD

`.github/workflows/ci.yml` runs on every push and pull request to `main`:

1. **test**
   - Starts Postgres and runs `pytest tests`.
   - Starts the FastAPI server with uvicorn and runs `pytest e2e` (Playwright, Chromium) against it.
   - If a test fails, the Playwright traces and screenshots are uploaded.
2. **build-and-push**: runs only if every test passes, on pushes to `main`.
   - Builds the image and smoke-tests it: `/health`, `/login` and `/register` must respond.
   - Pushes `htankeu/fastapi-calculator:latest` and `:<commit-sha>` to Docker Hub.

Required repository secrets (*Settings → Secrets and variables → Actions*): `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` (a Docker Hub access token with Read & Write scope).

## Project structure

```
app/
  main.py                 # app, static files, routers
  routers/users.py        # POST /register, /login (JWT) + /users/*
  routers/pages.py        # GET /register, /login, /dashboard (HTML)
  routers/calculations.py # calculation BREAD
  schemas/  models/  security.py  dependencies.py  calculator.py  database.py
  static/
    register.html  login.html  dashboard.html
    css/style.css
    js/auth.js  js/register.js  js/login.js  js/dashboard.js
tests/                    # pytest integration tests (API + DB)
e2e/                      # Playwright E2E tests
.github/workflows/ci.yml
docs/REFLECTION.md
```

## Troubleshooting

- **`container name "/postgres_db" is already in use`**: run `docker rm -f postgres_db fastapi_app pgadmin`.
- **`column users.password_hash does not exist`**: the volume holds an old schema. Reset it with `docker compose down -v`.
- **`Executable doesn't exist ... chromium`**: run `playwright install chromium` inside your virtualenv.
