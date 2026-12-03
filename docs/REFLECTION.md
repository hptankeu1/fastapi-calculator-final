# Reflection: JWT Authentication, Front-End Pages and Playwright E2E Tests

## What I built

In this module I connected a browser front end to the authentication back end. `POST /register` validates the data, hashes the password and returns a JWT. `POST /login` returns a JWT for valid credentials and a 401 otherwise. I built register, login and dashboard pages in plain HTML, CSS and JavaScript, with client-side validation and the token stored in `localStorage`. Ten Playwright tests drive a real Chromium browser through the positive and negative flows. The GitHub Actions pipeline now starts a database and a live server, runs both the integration tests and the Playwright tests, and only then pushes the image to Docker Hub.

## Key experiences

- **Validation on both sides.** The front end checks the email format, password length and the password confirmation so the user gets instant feedback. The server enforces the same rules with Pydantic, because client-side checks can be skipped by anyone calling the API directly. I kept the rules identical: at least 8 characters, with a letter and a number.
- **How the JWT flows through the app.** After login the token goes into `localStorage`. The dashboard sends it back as `Authorization: Bearer <token>` to load `/users/me`. If the server answers 401, the page clears the token and returns to the login page. That made the stateless token model concrete for me.
- **E2E vs integration tests.** The pytest integration tests check the API and the database directly. Playwright checks what a user actually sees: that the error message appears, that the token is saved and that the page redirects. For the short-password test I also recorded network requests, to prove the form never reached the server.
- **Stable selectors.** Using `id` and `data-testid` attributes, plus Playwright's `expect()` that retries automatically, made the tests reliable without any `sleep()` calls.

## Challenges and how I solved them

1. **Browser validation hiding my messages.** With `type="email"` and `required`, Chrome showed its own popup and my JavaScript never ran, so the tests couldn't find my error text. Adding `novalidate` to the forms let my own validation and messages take over.
2. **The success message vs the redirect.** After a successful login the page redirects to the dashboard. If the redirect happened immediately, the test could miss the success message. I added a short delay before redirecting and used `page.expect_response()` to wait for the server's reply before checking the UI.
3. **Starting the server for E2E tests.** Playwright needs a running app. In CI the workflow starts uvicorn and waits for `/health` before running the tests. Locally, a session fixture starts the server automatically on a free port, so `pytest e2e` works with one command.
4. **Test data collisions.** Repeated runs against the same database failed on duplicate emails. Each test now generates a unique email with `uuid`, so tests are independent and can run in any order.
5. **Installing browsers in CI.** The GitHub runner has no Chromium for Playwright, so I added `playwright install --with-deps chromium`. If a test fails, the workflow uploads Playwright traces and screenshots to make debugging easier.

## Next steps (Module 14)

- Add the calculation BREAD screens to the dashboard, using the same `authFetch()` helper.
- Handle token expiry on the front end.
- Consider an httpOnly cookie instead of `localStorage`, to reduce exposure to XSS.
