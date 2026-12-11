DEMO = {"email": "demo@spendly.com", "password": "demo123"}
ERROR = b"Invalid email or password."


def login(client, **data):
    return client.post("/login", data=data)


def test_get_login_renders_empty_form(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"auth-error" not in response.data


def test_valid_login_redirects_and_shows_sign_out(client):
    response = login(client, **DEMO)
    assert response.status_code == 302
    assert response.headers["Location"] == "/profile"
    page = client.get("/").data
    assert b"Sign out" in page
    assert b"Get started" not in page


def test_email_case_and_whitespace_ignored(client):
    response = login(client, email="  Demo@Spendly.com ", password="demo123")
    assert response.status_code == 302


def test_wrong_password_rejected(client):
    response = login(client, email=DEMO["email"], password="wrong-password")
    assert response.status_code == 400
    assert ERROR in response.data


def test_unknown_email_same_error(client):
    response = login(client, email="nobody@example.com", password="demo123")
    assert response.status_code == 400
    assert ERROR in response.data


def test_blank_and_missing_fields_rejected(client):
    for data in ({}, {"email": ""}, {"password": ""}, {"email": DEMO["email"]},
                 {"password": "demo123"}, {"email": DEMO["email"], "password": ""}):
        response = login(client, **data)
        assert response.status_code == 400


def test_error_keeps_email_and_empties_password(client):
    response = login(client, email=DEMO["email"], password="wrong-password")
    assert b'value="demo@spendly.com"' in response.data
    assert b"wrong-password" not in response.data


def test_logged_in_login_redirects(client):
    login(client, **DEMO)
    assert client.get("/login").status_code == 302
    response = login(client, email="other@example.com", password="whatever1")
    assert response.status_code == 302


def test_logged_in_register_redirects(client):
    login(client, **DEMO)
    assert client.get("/register").status_code == 302
    response = client.post(
        "/register",
        data={"name": "New User", "email": "new@example.com", "password": "password123"},
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "/"
    client.get("/logout")
    assert login(client, email="new@example.com", password="password123").status_code == 400


def test_logout_clears_session(client):
    login(client, **DEMO)
    response = client.get("/logout")
    assert response.status_code == 302
    assert response.headers["Location"] == "/"
    page = client.get("/").data
    assert b"Sign in" in page
    assert b"Sign out" not in page


def test_logout_when_logged_out(client):
    response = client.get("/logout")
    assert response.status_code == 302


def test_registered_user_can_log_in(client):
    client.post(
        "/register",
        data={"name": "New User", "email": "new@example.com", "password": "password123"},
    )
    response = login(client, email="new@example.com", password="password123")
    assert response.status_code == 302
    assert response.headers["Location"] == "/profile"
