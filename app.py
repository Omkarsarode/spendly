import os
from datetime import date, datetime

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import (
    create_user,
    get_category_totals,
    get_db,
    get_expense_summary,
    get_recent_expenses,
    get_user_by_email,
    get_user_by_id,
    init_db,
    seed_db,
)

app = Flask(__name__)
# Development-only fallback; set SECRET_KEY in the environment for any real deployment.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-insecure-secret-key")


@app.template_filter("inr")
def inr(value):
    """Format a number as rupees with Indian digit grouping, e.g. ₹1,23,456.00."""
    amount = f"{abs(value or 0):.2f}"
    whole, fraction = amount.split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    sign = "-" if (value or 0) < 0 else ""
    return f"{sign}₹{whole}.{fraction}"


@app.template_filter("datefmt")
def datefmt(value):
    """Format a 'YYYY-MM-DD ...' string as '11 Dec 2026'; blank-safe."""
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").strftime("%d %b %Y")
    except (TypeError, ValueError):
        return "—"


def parse_date_range(raw_from, raw_to):
    """Return (date_from, date_to, error); blank means no limit."""
    try:
        for value in (raw_from, raw_to):
            # Round-trip rejects other ISO spellings such as 20260101.
            if value and date.fromisoformat(value).isoformat() != value:
                raise ValueError
    except ValueError:
        return None, None, "Enter dates as YYYY-MM-DD."
    if raw_from and raw_to and raw_from > raw_to:
        return None, None, '"From" date must be on or before "To" date.'
    return raw_from or None, raw_to or None, None


with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("landing"))

    if request.method != "POST":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not name or not email or not password.strip():
        error = "All fields are required."
    elif (
        any(char.isspace() for char in email)
        or email.count("@") != 1
        or not all(email.split("@"))
    ):
        error = "Please enter a valid email address."
    elif len(password) < 8:
        error = "Password must be at least 8 characters."
    elif create_user(name, email, password) is None:
        error = "That email is already registered."
    else:
        return redirect(url_for("login"))

    return render_template(
        "register.html", error=error, name=name, email=email
    ), 400


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("profile"))

    if request.method != "POST":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    user = get_user_by_email(email) if email and password else None
    if user is None or not check_password_hash(user["password_hash"], password):
        return render_template(
            "login.html", error="Invalid email or password.", email=email
        ), 400

    session.clear()
    session["user_id"] = user["id"]
    return redirect(url_for("profile"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    user = get_user_by_id(user_id)
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    raw_from = request.args.get("from", "")
    raw_to = request.args.get("to", "")
    date_from, date_to, error = parse_date_range(raw_from, raw_to)

    categories = get_category_totals(user_id, date_from, date_to)
    return render_template(
        "profile.html",
        user=user,
        summary=get_expense_summary(user_id, date_from, date_to),
        categories=categories,
        top_category=categories[0] if categories else None,
        recent_expenses=get_recent_expenses(
            user_id, date_from=date_from, date_to=date_to
        ),
        date_from=raw_from,
        date_to=raw_to,
        error=error,
        is_filtered=bool(date_from or date_to),
    ), 400 if error else 200


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
