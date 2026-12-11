# Spec: Login and Logout

## Overview
The login page at `/login` renders a form that posts to `/login`, but the route in `app.py` only
accepts `GET`, so submitting it returns `405 Method Not Allowed`, and `/logout` is a placeholder
that returns a raw string. This step makes authentication work: verify the submitted email and
password against the `users` table, store the user's id in a Flask session on success, and clear the
session on logout. It builds on the accounts created in Step 2 and provides the session that the
profile and expense steps (4, 7, 8, 9) will use to identify the current user.

## Depends on
- Step 1 — Database Setup (`users` table, `get_db()`, `init_db()`, `seed_db()`)
- Step 2 — Registration (`create_user()`, users with Werkzeug password hashes, redirect to `/login`)

## Routes
- `GET /login` — render `login.html` (existing behaviour unchanged); if already logged in, redirect
  (`302`) to `url_for('landing')` — public
- `POST /login` — validate input, check credentials, store `user_id` in `session`, redirect (`302`)
  to `url_for('landing')` on success; re-render `login.html` with `error` (HTTP `400`) and the
  entered `email` on failure — public
- `GET /logout` — clear the session and redirect (`302`) to `url_for('landing')` — logged-in
  (harmless no-op redirect if no session exists)

*(Note: `/profile` is still a stub, so the post-login redirect targets the landing page. Step 4 can
change it to the profile page.)*

## Database changes
No schema changes. The `users` table already has `id`, `name`, `email` (unique), `password_hash`,
and `created_at`.

Add one helper in `database/db.py` (using the existing `get_db()`):
- `get_user_by_email(email)`
  - Strips and lowercases `email`.
  - Opens a connection with `get_db()`, runs a parameterised
    `SELECT id, name, email, password_hash FROM users WHERE email = ?` query, and returns the
    `sqlite3.Row` or `None` if no match.
  - Always closes the connection in a `finally` block.

Password verification uses `werkzeug.security.check_password_hash` in the route, so the hash never
leaves the DB layer except as part of the returned row.

## Templates
- **Create:** none
- **Modify:** `templates/login.html`
  - Replace hardcoded `action="/login"` with `action="{{ url_for('login') }}"`.
  - Keep the entered `email` filled in on error re-render (`value="{{ email or '' }}"`).
  - Never refill the `password` input.
  - Keep the existing `{% if error %}` block as-is.
- **Modify:** `templates/base.html`
  - In the navbar, when `session.get('user_id')` is set, show a "Sign out" link
    (`url_for('logout')`) instead of the "Sign in" and "Get started" links. Logged-out navbar is
    unchanged.

## Files to change
- `app.py` — import `session` and `check_password_hash`; set `app.secret_key`; accept `GET` and
  `POST` on `/login`; implement `/logout`; import `get_user_by_email` from `database.db`
- `database/db.py` — add `get_user_by_email(email)`
- `templates/login.html` — update form `action` and preserve `email` on error
- `templates/base.html` — conditional navbar links based on session
- `CLAUDE.md` — update the `Implemented vs stub routes` table (`POST /login` and `GET /logout`
  implemented) and add `get_user_by_email()` to the `database/db.py` architecture summary

## Files to create
None.

## New dependencies
None (`flask` and `werkzeug` are already in `requirements.txt`).

## Rules for implementation
- Follow `CLAUDE.md` conventions: PEP 8, `snake_case`, no SQLAlchemy/ORMs, parameterised `?` SQL
  queries only, and DB logic in `database/db.py` (never inline in route handlers).
- Verify passwords with `werkzeug.security.check_password_hash`; never compare plaintext or store
  the password in the session.
- Use CSS variables — never hardcode hex values in any CSS touched by this step.
- All templates extend `base.html`.
- Use `url_for()` for every internal link and redirect in files touched by this step.
- Read POST form fields safely with `request.form.get("email", "")` and
  `request.form.get("password", "")` so missing keys do not raise `KeyError`.
- Strip and lowercase `email` before lookup; do not strip `password`.
- Use one generic error message (e.g. "Invalid email or password.") for both unknown email and wrong
  password, so the response does not reveal which emails are registered. A blank email or password
  also shows an error.
- Store only `session["user_id"]` on login. Call `session.clear()` before setting it to avoid
  session fixation.
- Read `app.secret_key` from an environment variable (e.g. `SECRET_KEY`) with a clearly-labelled
  development fallback; do not add a new package for config.
- Logout is `GET /logout` as listed in `CLAUDE.md`; do not change its method.
- Do not implement `/profile`, expense routes, or any other stub route. Do not add `flash()`.

## Definition of done
- [ ] `GET /login` still renders the empty sign-in form without errors
- [ ] Submitting `demo@spendly.com` / `demo123` redirects (`302`) to `/`, and the navbar then shows
      "Sign out" instead of "Sign in" and "Get started"
- [ ] The email is matched case-insensitively and ignoring surrounding whitespace
      (`  Demo@Spendly.com ` logs in)
- [ ] A wrong password for a real email shows "Invalid email or password." with HTTP `400`
- [ ] An unregistered email shows the same error message as a wrong password
- [ ] A blank or omitted email or password sent directly to `POST /login` shows an error and does not
      raise a `KeyError` or `500`
- [ ] After any error, `email` remains filled in and the `password` field is empty
- [ ] While logged in, visiting `/login` redirects to `/`
- [ ] `GET /logout` clears the session, redirects to `/`, and the navbar shows "Sign in" and
      "Get started" again
- [ ] `GET /logout` while logged out redirects to `/` without an error
- [ ] A user registered via `/register` can sign in with their new credentials
- [ ] `python app.py` starts without errors on port 5001
