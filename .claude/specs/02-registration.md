# Spec: Registration

## Overview
The registration page at `/register` renders a form that posts to `/register`, but the route in
`app.py` only accepts `GET`, so submitting it returns `405 Method Not Allowed`. This step makes
account creation work: validate the submitted `name`, `email`, and `password` on the server, hash
the password with Werkzeug, and store the new user in the `users` table. It builds on the data
layer from Step 1 (`init_db()`, `seed_db()`, `get_db()`) and provides the accounts that later
authentication, profile, and expense steps depend on.

## Depends on
- Step 1 — Database Setup (`users` table, `get_db()`, `init_db()`, and `seed_db()` in `database/db.py`)
- Existing `GET /login` route in `app.py` (required for `url_for('login')` redirect)

## Routes
- `GET /register` — render `register.html` (existing behaviour unchanged) — public
- `POST /register` — validate input, create the user via `create_user()`, and redirect (`302`) to
  `url_for('login')` on success; re-render `register.html` with `error` (HTTP `400`) on validation
  or duplicate-email failure — public

*(Note: If an external test harness asserts HTTP `200` on invalid form submissions instead of `400`,
return `render_template(...)` without a status code.)*

## Database changes
No schema changes. The `users` table in `database/db.py` already has `id`, `name`, `email`
(unique), `password_hash`, and `created_at`.

Add one helper in `database/db.py` (using the existing `get_db()` and `generate_password_hash`
import):
- `create_user(name, email, password)`
  - Strips surrounding whitespace from `name` and strips/lowercases `email`.
  - Hashes `password` with `generate_password_hash(password)`.
  - Opens a connection with `get_db()`, inserts `(name, email, password_hash)` with a
    parameterised `?` query, calls `conn.commit()`, and returns `cursor.lastrowid`.
  - Catches `sqlite3.IntegrityError` (duplicate email) and returns `None`.
  - Always closes the connection in a `finally` block.

## Templates
- **Create:** none
- **Modify:** `templates/register.html`
  - Replace hardcoded `action="/register"` with `action="{{ url_for('register') }}"`.
  - Keep entered `name` and `email` filled in on error re-render using safe defaults
    (`value="{{ name or '' }}"` and `value="{{ email or '' }}"`).
  - Never refill the `password` input.
  - Keep the existing `{% if error %}` block as-is.

## Files to change
- `app.py` — accept `GET` and `POST` on `/register`; import `request`, `redirect`, `url_for` from
  `flask` and `create_user` from `database.db`
- `database/db.py` — add `create_user(name, email, password)`
- `templates/register.html` — update form `action` and preserve `name`/`email` values on error
- `CLAUDE.md` — add `POST /register` to the `Implemented vs stub routes` table, add `create_user()`
  to the `database/db.py` architecture summary, and remove the outdated warning that
  `database/db.py is currently empty`

## Files to create
None.

## New dependencies
None (`flask` and `werkzeug` are already in `requirements.txt`).

## Rules for implementation
- Follow `CLAUDE.md` conventions: PEP 8, `snake_case`, no SQLAlchemy/ORMs, parameterised `?` SQL
  queries only, and DB logic in `database/db.py` (never inline in route handlers).
- Hash passwords with `werkzeug.security.generate_password_hash`.
- Use `url_for()` for internal links and redirects in files touched by this step (leave unrelated
  templates like `login.html` and `base.html` unchanged).
- Read POST form fields safely with `request.form.get("name", "")`, `request.form.get("email", "")`,
  and `request.form.get("password", "")` so missing keys in direct requests do not raise `KeyError`.
- Perform full server-side validation without relying on HTML `required` or `type="email"`
  attributes:
  1. Strip surrounding whitespace from `name` and `email`, and lowercase `email` (preserve
     spaces inside `password`—do not strip valid passwords).
  2. Require non-empty `name`, non-empty `email`, and non-empty/non-whitespace-only `password`.
  3. Validate `email`: no whitespace anywhere in the string, exactly one `@`, and non-empty text on
     both sides of `@`.
  4. Require `len(password) >= 8`.
  5. Call `create_user(name, email, password)`; if it returns `None`, set `error` indicating the
     email is already registered.
- On any validation or duplicate-email failure, re-render `register.html` with `error`, `name`, and
  `email` (never `password`).
- Do not log the user in, start a session, configure `secret_key`, or call `flash()`.
- Do not implement `POST /login` or any stub route.

## Definition of done
- [ ] `GET /register` still renders the empty registration form without errors
- [ ] Submitting a valid name, unused email, and 8+ character password redirects (`302`) to `/login`
- [ ] The new user appears once in `users` with trimmed `name`, lowercased/trimmed `email`, and a
      Werkzeug password hash (not plaintext)
- [ ] Registering `demo@spendly.com` (seeded in `seed_db()`) in any letter case or with surrounding
      whitespace shows an error in `register.html` and adds no row
- [ ] A blank, whitespace-only, or omitted `name` shows an error and adds no row
- [ ] An invalid or omitted `email` (e.g. missing `@`, empty local/domain part, multiple `@`, or
      internal spaces) sent directly to `POST /register` shows an error and adds no row
- [ ] A missing, whitespace-only, or under-8-character `password` shows an error and adds no row
- [ ] After any error, `name` and `email` remain filled in and the `password` field is empty
- [ ] `python app.py` starts without errors on port 5001read  