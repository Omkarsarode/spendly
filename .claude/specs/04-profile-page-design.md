# Spec: Profile Page Design

## Overview
`/profile` is still a placeholder in `app.py` that returns the raw string "Profile page — coming in
Step 4". This step replaces it with a real, designed profile page for the signed-in user. The page
shows who they are (name, email, member-since date), a summary of their spending (total spent, number
of expenses, top category), a per-category breakdown, and a list of recent expenses. It is the first
page that depends on the session created in Step 3 and the first to read the `expenses` table, which
sets up the data layer that the expense steps (7, 8, 9) will build on.

## Depends on
- Step 1 — Database Setup (`users` and `expenses` tables, `get_db()`, `seed_db()`)
- Step 2 — Registration (users exist)
- Step 3 — Login and Logout (`session["user_id"]`)

## Routes
- `GET /profile` — render `profile.html` for the current user with summary, category breakdown, and
  recent expenses — logged-in. If there is no session, redirect (`302`) to `url_for('login')`. If the
  session's `user_id` no longer matches a user, clear the session and redirect to `url_for('login')`.

No other new routes. Do not implement `/expenses/add`, `/expenses/<id>/edit`, or
`/expenses/<id>/delete`.

## Database changes
No schema changes. Verified against `database/db.py`: `users` has `id`, `name`, `email`,
`password_hash`, `created_at`; `expenses` has `id`, `user_id`, `amount`, `category`, `date`,
`description`, `created_at`.

Add these helpers to `database/db.py` (each uses `get_db()`, parameterised `?` queries, and closes the
connection in a `finally` block):
- `get_user_by_id(user_id)` — returns a row with `id, name, email, created_at` (never
  `password_hash`) or `None`.
- `get_expense_summary(user_id)` — returns `total` (sum of `amount`, `0` if none) and `count`.
- `get_category_totals(user_id)` — returns `(category, total)` rows ordered by total descending.
- `get_recent_expenses(user_id, limit=10)` — returns `id, amount, category, date, description`
  ordered by `date` descending, then `id` descending.

## Templates
- **Create:** `templates/profile.html` — extends `base.html`; sections for the profile header, stat
  cards, category breakdown, and recent expenses table with an empty state ("No expenses yet.").
- **Modify:** `templates/base.html` — when logged in, add a "Profile" link (`url_for('profile')`)
  beside "Sign out" in the navbar. Add `{% block head %}` usage only; no inline `<style>`.

## Files to change
- `app.py` — replace the `/profile` stub with the real route; import the new `db.py` helpers
- `database/db.py` — add the four helpers above
- `templates/base.html` — "Profile" navbar link when logged in
- `CLAUDE.md` — update the routes table (`GET /profile` implemented, login required), add the new
  helpers to the `database/db.py` summary, and correct the "hardcoded data" wording. The table
  currently says `/profile` is implemented with hardcoded data, but `app.py` on `main` is still a
  stub.

## Files to create
- `templates/profile.html`
- `static/css/profile.css` — profile-page-only styles, loaded via `{% block head %}` in
  `profile.html`

## New dependencies
No new dependencies.

## Rules for implementation
- Follow `CLAUDE.md`: PEP 8, `snake_case`, route function fetches data and renders only.
- No SQLAlchemy or ORMs.
- Parameterised queries only — never f-strings in SQL.
- Passwords hashed with werkzeug (unchanged; never select or display `password_hash` on this page).
- Use CSS variables from `style.css` (`--accent`, `--paper-card`, `--border`, `--radius-md`, etc.) —
  never hardcode hex values in `profile.css`.
- All templates extend `base.html`.
- Use `url_for()` for every internal link and redirect; never hardcode URLs.
- Every query is scoped by the session's `user_id`; a user must never see another user's expenses.
- Use `abort()` for HTTP errors, not raw strings.
- Styles go in `static/css/profile.css`, not inline `<style>` tags. Vanilla JS only, and none is
  required.
- Format amounts consistently as rupees with two decimals (e.g. `₹1,850.00`) via a Jinja filter or
  inline formatting, not by hand-concatenating strings in the route.
- The page must be responsive: stat cards and tables stack on narrow screens.

## Definition of done
- [ ] Visiting `/profile` while logged out redirects (`302`) to `/login`
- [ ] Logging in as `demo@spendly.com` / `demo123` and opening `/profile` renders a designed page
      (HTTP `200`), not a raw string
- [ ] The header shows the user's name, email, and member-since date, and never the password hash
- [ ] Stat cards show total spent, number of expenses, and top category, matching the seeded data
      (8 expenses, total ₹6,140.25, top category Shopping)
- [ ] The category breakdown lists each category with its total, highest first
- [ ] The recent expenses table shows the most recent expenses newest-first, each with date,
      description, category, and amount
- [ ] A newly registered user with no expenses sees zero totals and the "No expenses yet." empty
      state, with no `500`
- [ ] A user can't see another user's expenses (log in as a second user and confirm the demo data
      is absent)
- [ ] If the session `user_id` points to a user that doesn't exist, `/profile` clears the session
      and redirects to `/login`
- [ ] The navbar shows "Profile" and "Sign out" when logged in, and "Sign in" and "Get started" when
      logged out
- [ ] `profile.css` contains no hardcoded hex values, and `profile.html` has no inline `<style>`
- [ ] The layout stacks cleanly at a ~375px viewport width

