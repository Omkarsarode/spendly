# Spec: Date Filter

## Overview
`/profile` currently summarises every expense the user has ever recorded. This step adds a date range
filter so the signed-in user can answer "what did I spend between these two dates?". The user picks a
"From" and/or "To" date, and the stat cards, category breakdown and recent expenses table all reflect
only that range. The range is carried in the query string, so a filtered view can be reloaded or
bookmarked. No JavaScript is needed.

## Depends on
- Step 1 — Database Setup (`expenses` table with a `date` column)
- Step 3 — Login and Logout (`session["user_id"]`)
- Step 4 — Profile Page Design (`/profile` and its summary, category and recent-expense helpers)

## Routes
No new routes. One existing route changes:

- `GET /profile?from=YYYY-MM-DD&to=YYYY-MM-DD` — render the profile filtered to the date range —
  logged-in.
  - Both parameters are optional. Only `from` means "on or after"; only `to` means "on or before".
  - Both ends are inclusive.
  - Missing or empty parameters mean no limit, so plain `/profile` behaves as it does today.
  - A value that is not a real `YYYY-MM-DD` date, or `from` later than `to`, renders the page with an
    error message, unfiltered data and status `400`.
  - Logged-out requests still redirect to `url_for('login')`.

## Database changes
No database changes. Verified against `database/db.py`: `expenses.date` is `TEXT NOT NULL` and holds
ISO `YYYY-MM-DD` values.

`get_expense_summary`, `get_category_totals` and `get_recent_expenses` each gain optional
`date_from=None` and `date_to=None` arguments. The SQL stays a fixed string, for example
`AND (? IS NULL OR date(date) >= ?)` and `AND (? IS NULL OR date(date) <= ?)`.

## Templates
- **Create:** none
- **Modify:** `templates/profile.html`
  - Add a `GET` form below the profile header with two `<input type="date">` fields named `from` and
    `to` (each with a `<label>`), an "Apply" button, and a "Clear" link to `url_for('profile')`.
  - The inputs keep the submitted values after the page reloads.
  - Show the error message when the input is invalid.
  - When a filter is active and nothing matches, both empty states read "No expenses in this date
    range." Without a filter they keep their current text.

## Files to change
- `app.py` — read and validate `from` and `to`, pass them to the three helpers, pass the values and
  any error to the template
- `database/db.py` — add the optional date arguments to the three helpers
- `templates/profile.html` — filter form, error message, filtered empty states
- `static/css/profile.css` — styles for the filter form, including the narrow-screen layout

## Files to create
None.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs.
- Parameterised queries only — never f-strings or string concatenation in SQL.
- Passwords hashed with werkzeug (unchanged by this step).
- Use CSS variables — never hardcode hex values.
- All templates extend `base.html`.
- Use `url_for()` for the form action and the "Clear" link.
- Every query stays scoped by the session's `user_id`.
- DB logic stays in `database/db.py`; keep date parsing in a small helper in `app.py` so the route
  stays readable.
- No JavaScript.
- "Recent expenses" keeps its limit of 10, applied after filtering. The stat cards and category
  breakdown cover every expense in the range.

## Definition of done
Amounts below assume the demo user's freshly seeded data, using the month those expenses are dated in.

- [ ] `/profile` with no parameters shows the same data as before this step
- [ ] From the 1st to the 8th shows 3 expenses, total ₹2,420.50, top category Bills
- [ ] From and To both set to the 8th shows only the ₹1,850.00 electricity bill (inclusive ends)
- [ ] Only "From" set to the 20th shows 3 expenses (20th, 24th, 28th)
- [ ] Only "To" set to the 4th shows 2 expenses (1st, 4th)
- [ ] A range with no expenses shows ₹0.00, count 0, top category "—" and "No expenses in this date
      range.", with no `500`
- [ ] The date inputs still show the chosen values after clicking "Apply"
- [ ] "Clear" returns to `/profile` with all expenses
- [ ] `/profile?from=abc`, `/profile?from=2026-02-30` and a `from` later than `to` each show an error
      with status `400`
- [ ] A second user filtering the same range never sees the demo user's expenses
- [ ] `/profile?from=2026-01-01` while logged out redirects to `/login`
- [ ] The filter form stacks cleanly at a ~375px viewport width
- [ ] Existing tests still pass (`pytest`)
