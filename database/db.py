import sqlite3
from datetime import date
from pathlib import Path

from werkzeug.security import generate_password_hash

DB_PATH = Path(__file__).resolve().parent.parent / "expense_tracker.db"


def get_db():
    """Return a SQLite connection with row access by name and foreign keys on."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables. Safe to call repeatedly."""
    conn = get_db()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                email         TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at    TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL REFERENCES users(id),
                amount      REAL NOT NULL,
                category    TEXT NOT NULL,
                date        TEXT NOT NULL,
                description TEXT,
                created_at  TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.commit()
    finally:
        conn.close()


def seed_db():
    """Insert the demo user and sample expenses if there are no users yet."""
    conn = get_db()
    try:
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0:
            return

        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@spendly.com", generate_password_hash("demo123")),
        )
        user_id = cursor.lastrowid

        # (day of current month, amount, category, description)
        samples = [
            (1, 450.00, "Food", "Groceries"),
            (4, 120.50, "Transport", "Metro card recharge"),
            (8, 1850.00, "Bills", "Electricity bill"),
            (12, 600.00, "Health", "Pharmacy"),
            (16, 350.00, "Entertainment", "Movie tickets"),
            (20, 2199.00, "Shopping", "Running shoes"),
            (24, 250.00, "Other", "Gift wrapping"),
            (28, 320.75, "Food", "Dinner out"),
        ]
        today = date.today()
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            [
                (user_id, amount, category, today.replace(day=day).isoformat(), description)
                for day, amount, category, description in samples
            ],
        )
        conn.commit()
    finally:
        conn.close()


def create_user(name, email, password):
    """Insert a new user and return its id, or None if the email is taken."""
    password_hash = generate_password_hash(password)
    conn = get_db()
    try:
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name.strip(), email.strip().lower(), password_hash),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_user_by_id(user_id):
    """Return the user row (id, name, email, created_at) or None."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT id, name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()


def get_expense_summary(user_id, date_from=None, date_to=None):
    """Return one row with the user's expense total and count."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count "
            "FROM expenses WHERE user_id = ? "
            "AND (? IS NULL OR date(date) >= ?) "
            "AND (? IS NULL OR date(date) <= ?)",
            (user_id, date_from, date_from, date_to, date_to),
        ).fetchone()
    finally:
        conn.close()


def get_category_totals(user_id, date_from=None, date_to=None):
    """Return (category, total) rows for the user, highest total first."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT category, SUM(amount) AS total FROM expenses "
            "WHERE user_id = ? "
            "AND (? IS NULL OR date(date) >= ?) "
            "AND (? IS NULL OR date(date) <= ?) "
            "GROUP BY category ORDER BY total DESC, category ASC",
            (user_id, date_from, date_from, date_to, date_to),
        ).fetchall()
    finally:
        conn.close()


def get_recent_expenses(user_id, limit=10, date_from=None, date_to=None):
    """Return the user's most recent expenses, newest first."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT id, amount, category, date, description FROM expenses "
            "WHERE user_id = ? "
            "AND (? IS NULL OR date(date) >= ?) "
            "AND (? IS NULL OR date(date) <= ?) "
            "ORDER BY date DESC, id DESC LIMIT ?",
            (user_id, date_from, date_from, date_to, date_to, limit),
        ).fetchall()
    finally:
        conn.close()


def get_user_by_email(email):
    """Return the user row (id, name, email, password_hash) or None."""
    conn = get_db()
    try:
        return conn.execute(
            "SELECT id, name, email, password_hash FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
    finally:
        conn.close()
