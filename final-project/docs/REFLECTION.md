# Reflection: Final Project, User Profile & Password Change

## What I built

For the final project I added a **User Profile & Password Change** feature to my FastAPI calculator. Logged-in users can open a profile page from the dashboard, update their username and email, and change their password. The feature covers every layer of the app:
- Pydantic schemas for validation
- a small service module for the business rules
- two new authenticated routes
- a front-end page with client-side validation
- unit, integration and Playwright E2E tests

GitHub Actions runs all the tests and pushes the Docker image to Docker Hub only when they pass.

## Key experiences

- **Separating logic from routes.** I put the rules in `profile_service.py`: check that the current password is correct, hash the new one, and keep usernames and emails unique. That let me unit-test the password logic with a plain object and no database, and keep the routes very short.
- **Security decisions.**
  - Changing a password requires the current password, so a stolen session alone can't lock the real user out.
  - The new password must be strong and different from the old one, and it's stored as a bcrypt hash, never in plain text.
  - After a change, the front end clears the token and sends the user to log in again.
- **The right status codes.** Each problem gets its own code, which the page turns into a specific message: 400 for a wrong current password, 409 for a username or email that's already taken, 422 for invalid data and 401 for a missing token.
- **E2E tests as user stories.** The main Playwright test follows the whole journey: log in, open the profile, change the password, get redirected, see the old password fail, then log in with the new one. It caught problems that a single API test wouldn't, such as redirect timing and the token being removed from `localStorage`.

## Challenges and how I solved them

1. **Not disturbing the previous submission.** Module 14 wasn't graded yet, so I created a separate repository and a separate Docker Hub image (`fastapi-calculator-final`). I also renamed the Docker containers so the two projects can't conflict.
2. **Partial updates.** A user may change only the username, only the email, or both. The schema requires at least one field. The service compares against the current values, so keeping your own username isn't treated as a conflict.
3. **Duplicate checks.** Emails are stored in lower case, so the uniqueness check also lowercases the new email. Otherwise `Bob@Example.com` could slip past an existing `bob@example.com`.
4. **Not wasting requests.** The page only sends the fields that changed and shows "Nothing to update" when nothing did. The tests confirm that invalid forms never send a request.

## What I would improve next

- Invalidate old JWTs after a password change, for example with a `password_changed_at` column checked when the token is decoded. That would need an Alembic migration.
- Ask for the password again before changing the email, and add email verification.
- Add a "forgot password" flow with a reset link.
