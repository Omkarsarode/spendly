import re
from pathlib import Path

import app as app_module
from database import db

DEMO = {"email": "demo@spendly.com", "password": "demo123"}


def login(client, **data):
    return client.post("/login", data=data)


def test_profile_requires_login(client):
    response = client.get("/profile")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


def test_profile_shows_demo_data(client):
    login(client, **DEMO)
    response = client.get("/profile")
    assert response.status_code == 200
    page = response.data
    assert b"Demo User" in page
    assert b"demo@spendly.com" in page
    assert "₹6,140.25".encode() in page
    assert b"Shopping" in page
    assert b"password_hash" not in page
    assert b"scrypt" not in page and b"pbkdf2" not in page


def test_profile_ordering(client):
    login(client, **DEMO)
    page = client.get("/profile").data
    # category breakdown: Shopping (2199) is above Food (770.75)
    assert page.index(b"cat-name\">Shopping") < page.index(b"cat-name\">Food")
    # recent expenses: newest first
    assert page.index(b"Dinner out") < page.index(b"Groceries")


def test_new_user_sees_empty_state_and_no_demo_data(client):
    client.post(
        "/register",
        data={"name": "Asha", "email": "asha@example.com", "password": "password1"},
    )
    login(client, email="asha@example.com", password="password1")
    response = client.get("/profile")
    assert response.status_code == 200
    page = response.data
    assert b"No expenses yet." in page
    assert "₹0.00".encode() in page
    assert b"Running shoes" not in page
    assert b"Demo User" not in page


def test_stale_session_is_cleared(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 9999
    response = client.get("/profile")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"
    assert client.get("/login").status_code == 200


def test_navbar_profile_link(client):
    assert b">Profile<" not in client.get("/").data
    login(client, **DEMO)
    page = client.get("/").data
    assert b">Profile<" in page
    assert b"Sign out" in page
    assert b"Get started" not in page


def test_inr_filter():
    inr = app_module.inr
    assert inr(0) == "₹0.00"
    assert inr(None) == "₹0.00"
    assert inr(1850) == "₹1,850.00"
    assert inr(123456.5) == "₹1,23,456.50"
    assert inr(-250) == "-₹250.00"


def test_db_helpers(client):
    assert db.get_user_by_id(9999) is None
    user = db.get_user_by_id(1)
    assert "password_hash" not in user.keys()
    assert len(db.get_recent_expenses(1, limit=3)) == 3

    client.post(
        "/register",
        data={"name": "Asha", "email": "asha@example.com", "password": "password1"},
    )
    new_id = db.get_user_by_email("asha@example.com")["id"]
    summary = db.get_expense_summary(new_id)
    assert summary["total"] == 0 and summary["count"] == 0
    assert db.get_category_totals(new_id) == []


def test_profile_css_has_no_hex_and_page_has_no_inline_style(client):
    css = (Path(app_module.app.static_folder) / "css" / "profile.css").read_text()
    assert re.search(r"#[0-9a-fA-F]{3,8}\b", css) is None
    login(client, **DEMO)
    assert b"<style" not in client.get("/profile").data
