# Reflection: Calculation BREAD (Back End + Front End + E2E)

## What I built

This module completed the calculator as a full-stack application. The calculation BREAD endpoints from Module 12 are now connected to a dashboard where a logged-in user can add a calculation, browse their list, view one in detail, edit it and delete it. Every request carries the JWT from Module 13, and the server only returns calculations that belong to that user. I added 29 Playwright tests for the calculation screens, on top of the 10 authentication tests. GitHub Actions runs them together with the pytest integration tests before pushing the image to Docker Hub.

## Key experiences

- **One API client for the whole page.** I put every BREAD call in a small `CalculationsApi` object, with one function that adds the Bearer token and turns error responses into readable messages. The dashboard code then only has to handle the three cases that matter to a user: success, "not found" and "your session expired".
- **Validation in two places.** The browser checks for numbers, required fields, a valid operation and division by zero, so the user gets instant feedback with no wasted requests. The server repeats every rule with Pydantic, because anyone can call the API directly. One test injects a fake "power" operation into the page to show that both layers reject it.
- **Persistence isn't the same as display.** For Edit, a test that only checks the table could pass even if nothing was saved. My tests reload the page and also read the record back through the API, to prove the change is in the database.
- **Testing failures on purpose.** Playwright's `page.route()` let me fake a 500 error and a dropped connection, so I could confirm the page shows a clear message instead of failing silently. I also tested a real conflict: a calculation deleted in "another tab" while its edit form is open.

## Challenges and how I solved them

1. **Infinite results.** While testing large numbers I found that `1e308 × 10` overflows to infinity, which can't be returned as valid JSON. I added checks on both sides. The browser shows "Result is too large", and the server rejects `inf`, `nan` and out-of-range results with a 422.
2. **Number inputs and testing.** With `<input type="number">`, the browser silently throws away text like `abc`, so my own validation never saw it and couldn't be tested. Switching to text inputs with `inputmode="decimal"` keeps the numeric keyboard on phones and lets my validation report clear errors.
3. **Delete confirmation without `confirm()`.** The browser's built-in confirm dialog blocks the page and makes tests harder. I replaced it with an inline "Delete #id? Yes / Cancel" inside the table row, which works the same way for users and in Playwright.
4. **Test data isolation.** The E2E tests share one database, so each test registers its own user with a unique email and creates its own calculations through the API. Tests never depend on each other or on specific IDs.
5. **Expired sessions.** When the token is invalid, the dashboard clears it and redirects to `/login?expired=1`, which shows "Your session has expired". A dedicated test covers it.

## What I would improve next

- Pagination and filtering for users with many calculations.
- Store the JWT in an httpOnly cookie instead of `localStorage` for better XSS protection.
- Alembic migrations instead of `create_all()`.
