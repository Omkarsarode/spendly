"""Tests for .claude/specs/06-date-filter.md."""

from html.parser import HTMLParser

import pytest

from database import db

DEMO = {"email": "demo@spendly.com", "password": "demo123"}
OTHER = {"name": "Asha", "email": "asha@example.com", "password": "password1"}
CATEGORIES = {
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
}
RANGE_EMPTY = "No expenses in this date range."
EMPTY_RANGE = {"from": "2000-01-01", "to": "2000-01-31"}


class Page(HTMLParser):
    """Visible text nodes plus the form controls and links the spec names."""

    def __init__(self, response):
        super().__init__()
        self.texts = []
        self.forms = []
        self.inputs = {}
        self.label_for = set()
        self.wrapped_in_label = set()
        self.links = []
        self.buttons = []
        self._label_depth = 0
        self._skip_depth = 0
        self._link = None
        self._button = None
        self.feed(response.get_data(as_text=True))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = {key: value or "" for key, value in attrs}
        if tag in ("script", "style"):
            self._skip_depth += 1
        elif tag == "form":
            self.forms.append(attrs)
        elif tag == "label":
            self._label_depth += 1
            self.label_for.add(attrs.get("for"))
        elif tag == "input":
            name = attrs.get("name")
            if name:
                self.inputs[name] = attrs
                if self._label_depth:
                    self.wrapped_in_label.add(name)
            if attrs.get("type") == "submit":
                self.buttons.append(attrs.get("value", ""))
        elif tag == "a":
            self._link = [attrs.get("href"), ""]
        elif tag == "button":
            self._button = ""

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip_depth -= 1
        elif tag == "label":
            self._label_depth -= 1
        elif tag == "a" and self._link:
            self.links.append((self._link[0], self._link[1].strip()))
            self._link = None
        elif tag == "button" and self._button is not None:
            self.buttons.append(self._button.strip())
            self._button = None

    def handle_data(self, data):
        if self._skip_depth:
            return
        if self._link:
            self._link[1] += data
        if self._button is not None:
            self._button += data
        text = " ".join(data.split())
        if text:
            self.texts.append(text)

    def value(self, name):
        return self.inputs[name].get("value", "")

    def first_category(self):
        return next((text for text in self.texts if text in CATEGORIES), None)


def rupees(amount):
    # Plain thousands grouping matches the rupee format for amounts below 1 lakh.
    return f"₹{amount:,.2f}"


def login(client, email, password):
    response = client.post("/login", data={"email": email, "password": password})
    assert response.status_code == 302


def profile(client, **params):
    # "from" is a Python keyword, so callers pass "start" and "end".
    names = {"start": "from", "end": "to"}
    query = {names.get(key, key): value for key, value in params.items()}
    return client.get("/profile", query_string=query)


def seeded_expenses():
    conn = db.get_db()
    try:
        return conn.execute(
            "SELECT e.amount, e.category, e.date, e.description "
            "FROM expenses e JOIN users u ON u.id = e.user_id "
            "WHERE u.email = ? ORDER BY e.date DESC, e.id DESC",
            (DEMO["email"],),
        ).fetchall()
    finally:
        conn.close()


def in_days(rows, first=1, last=31):
    return [row for row in rows if first <= int(row["date"][-2:]) <= last]


def shown(page, rows):
    """Descriptions from rows that appear on the page, in page order."""
    wanted = {row["description"] for row in rows}
    return [text for text in page.texts if text in wanted]


def create_other_user(client, expenses=()):
    client.post("/register", data=OTHER)
    user_id = db.get_user_by_email(OTHER["email"])["id"]
    conn = db.get_db()
    try:
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            [(user_id, *expense) for expense in expenses],
        )
        conn.commit()
    finally:
        conn.close()
    return user_id


@pytest.fixture
def demo(client):
    login(client, **DEMO)
    return client


@pytest.fixture
def seeded(client):
    rows = seeded_expenses()
    assert len(rows) == 8
    assert len({row["description"] for row in rows}) == 8
    return rows


@pytest.fixture
def day(seeded):
    """ISO date for a day in the month the seeded expenses are dated in."""
    month = seeded[0]["date"][:7]
    return lambda number: f"{month}-{number:02d}"


def assert_all_expenses(page, seeded):
    assert "8" in page.texts
    assert "₹6,140.25" in page.texts
    assert page.first_category() == "Shopping"
    assert shown(page, seeded) == [row["description"] for row in seeded]


# No filter


def test_profile_without_parameters_shows_all_expenses(demo, seeded):
    response = profile(demo)

    assert response.status_code == 200
    page = Page(response)
    assert_all_expenses(page, seeded)
    assert RANGE_EMPTY not in page.texts


def test_empty_parameters_mean_no_limit(demo, seeded):
    response = profile(demo, start="", end="")

    assert response.status_code == 200
    assert_all_expenses(Page(response), seeded)


# Filtering


def test_first_to_eighth_shows_three_expenses_totals_and_top_category(
    demo, seeded, day
):
    response = profile(demo, start=day(1), end=day(8))

    assert response.status_code == 200
    page = Page(response)
    assert "3" in page.texts
    assert "₹2,420.50" in page.texts
    assert page.first_category() == "Bills"
    expected = in_days(seeded, 1, 8)
    assert len(expected) == 3
    assert shown(page, seeded) == [row["description"] for row in expected]


def test_category_breakdown_covers_only_the_range_highest_first(demo, seeded, day):
    page = Page(profile(demo, start=day(1), end=day(8)))

    totals = {}
    for row in in_days(seeded, 1, 8):
        totals[row["category"]] = totals.get(row["category"], 0) + row["amount"]

    assert {text for text in page.texts if text in CATEGORIES} == set(totals)
    for total in totals.values():
        assert rupees(total) in page.texts
    ranked = sorted(totals, key=totals.get, reverse=True)
    first_seen = list(dict.fromkeys(t for t in page.texts if t in CATEGORIES))
    assert first_seen == ranked


def test_same_from_and_to_shows_only_that_days_expense(demo, seeded, day):
    response = profile(demo, start=day(8), end=day(8))

    assert response.status_code == 200
    page = Page(response)
    (bill,) = in_days(seeded, 8, 8)
    assert "electricity" in bill["description"].lower()
    assert "1" in page.texts
    assert "₹1,850.00" in page.texts
    assert shown(page, seeded) == [bill["description"]]


def test_only_from_means_on_or_after(demo, seeded, day):
    response = profile(demo, start=day(20))

    assert response.status_code == 200
    page = Page(response)
    expected = in_days(seeded, first=20)
    assert [int(row["date"][-2:]) for row in expected] == [28, 24, 20]
    assert "3" in page.texts
    assert rupees(sum(row["amount"] for row in expected)) in page.texts
    assert shown(page, seeded) == [row["description"] for row in expected]


def test_only_to_means_on_or_before(demo, seeded, day):
    response = profile(demo, end=day(4))

    assert response.status_code == 200
    page = Page(response)
    expected = in_days(seeded, last=4)
    assert [int(row["date"][-2:]) for row in expected] == [4, 1]
    assert "2" in page.texts
    assert rupees(sum(row["amount"] for row in expected)) in page.texts
    assert shown(page, seeded) == [row["description"] for row in expected]


def test_empty_range_shows_zero_stats_and_both_empty_states(demo, seeded):
    response = demo.get("/profile", query_string=EMPTY_RANGE)

    assert response.status_code == 200
    page = Page(response)
    assert "0" in page.texts
    assert "₹0.00" in page.texts
    assert "—" in page.texts
    assert page.texts.count(RANGE_EMPTY) == 2
    assert shown(page, seeded) == []
    assert page.first_category() is None


def test_unfiltered_empty_state_keeps_its_text(client):
    create_other_user(client)
    login(client, OTHER["email"], OTHER["password"])

    page = Page(profile(client))

    assert "No expenses yet." in page.texts
    assert RANGE_EMPTY not in page.texts


def test_recent_limit_and_totals_apply_after_filtering(client):
    in_range = [
        (100.0, "Food", f"2025-03-{n:02d}", f"march-{n:02d}") for n in range(2, 13)
    ]
    oldest = (7.0, "Health", "2025-03-01", "march-01")
    newer = [
        (999.0, "Shopping", f"2025-06-{n:02d}", f"june-{n:02d}") for n in range(1, 12)
    ]
    create_other_user(client, [oldest, *in_range, *newer])
    login(client, OTHER["email"], OTHER["password"])

    page = Page(profile(client, start="2025-03-01", end="2025-03-31"))

    listed = [t for t in page.texts if t.startswith(("march-", "june-"))]
    assert listed == [f"march-{n:02d}" for n in range(12, 2, -1)]
    assert "12" in page.texts
    assert "₹1,107.00" in page.texts
    assert "Health" in page.texts
    assert "Shopping" not in page.texts


# Database helpers


def test_expense_summary_accepts_date_range(client, day):
    user_id = db.get_user_by_email(DEMO["email"])["id"]

    summary = db.get_expense_summary(user_id, date_from=day(1), date_to=day(8))

    assert summary["count"] == 3
    assert summary["total"] == pytest.approx(2420.50)


def test_category_totals_accept_date_range(client, day):
    user_id = db.get_user_by_email(DEMO["email"])["id"]

    rows = db.get_category_totals(user_id, date_from=day(8), date_to=day(8))

    assert [(row["category"], row["total"]) for row in rows] == [("Bills", 1850.0)]


def test_recent_expenses_accept_date_range(client, day):
    user_id = db.get_user_by_email(DEMO["email"])["id"]

    rows = db.get_recent_expenses(user_id, date_from=day(8), date_to=day(8))

    assert [(row["date"], row["amount"]) for row in rows] == [(day(8), 1850.0)]


# Filter form


def test_filter_form_is_a_get_form_to_profile(demo):
    page = Page(profile(demo))

    assert any(
        form.get("action", "").split("?")[0] == "/profile"
        and form.get("method", "get").lower() == "get"
        for form in page.forms
    )


@pytest.mark.parametrize("name", ["from", "to"])
def test_filter_form_has_labelled_date_input(demo, name):
    page = Page(profile(demo))

    field = page.inputs[name]
    assert field["type"] == "date"
    assert name in page.wrapped_in_label or (
        field.get("id") and field["id"] in page.label_for
    )


def test_filter_form_has_apply_button(demo):
    assert "Apply" in Page(profile(demo)).buttons


def test_date_inputs_keep_submitted_values(demo, day):
    page = Page(profile(demo, start=day(1), end=day(8)))

    assert page.value("from") == day(1)
    assert page.value("to") == day(8)


@pytest.mark.parametrize("given, blank", [("from", "to"), ("to", "from")])
def test_date_input_left_blank_stays_blank(demo, day, given, blank):
    page = Page(demo.get("/profile", query_string={given: day(8), blank: ""}))

    assert page.value(given) == day(8)
    assert page.value(blank) == ""


def test_clear_link_returns_to_all_expenses(demo, seeded, day):
    filtered = Page(profile(demo, start=day(8), end=day(8)))
    hrefs = [href for href, text in filtered.links if text == "Clear"]
    assert hrefs == ["/profile"]

    response = demo.get(hrefs[0])

    assert response.status_code == 200
    page = Page(response)
    assert_all_expenses(page, seeded)
    assert page.value("from") == ""
    assert page.value("to") == ""


# Invalid input


@pytest.mark.parametrize(
    "query",
    [
        "from=abc",
        "to=abc",
        "from=2026-02-30",
        "to=2026-02-30",
        "from=2026-13-01",
        "from=01-02-2026",
        "from=20260101",
        "from=2026-1-5",
        "from=2026-02-02&to=2026-02-01",
        "from=2000-01-01&to=abc",
        "from=abc&to=2000-01-31",
    ],
)
def test_invalid_input_shows_error_with_unfiltered_data(demo, seeded, query):
    plain = Page(profile(demo))

    response = demo.get(f"/profile?{query}")

    assert response.status_code == 400
    page = Page(response)
    assert_all_expenses(page, seeded)
    # The spec gives no wording, so look for any text the plain page lacks.
    assert set(page.texts) - set(plain.texts), "no error message shown"


def test_reversed_range_keeps_submitted_values(demo, day):
    response = profile(demo, start=day(20), end=day(8))

    assert response.status_code == 400
    page = Page(response)
    assert page.value("from") == day(20)
    assert page.value("to") == day(8)


# Access control and data isolation


@pytest.mark.parametrize(
    "query",
    ["from=2026-01-01", "to=2026-01-01", "from=abc"],
)
def test_logged_out_filter_request_redirects_to_login(client, query):
    response = client.get(f"/profile?{query}")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


def test_second_user_never_sees_demo_expenses(client, seeded, day):
    create_other_user(client)
    login(client, OTHER["email"], OTHER["password"])

    response = profile(client, start=day(1), end=day(28))

    assert response.status_code == 200
    page = Page(response)
    assert shown(page, seeded) == []
    assert "₹0.00" in page.texts
    assert page.texts.count(RANGE_EMPTY) == 2


def test_second_user_filter_totals_only_their_own_expenses(client, seeded, day):
    create_other_user(client, [(12.34, "Other", day(8), "asha-only")])
    login(client, OTHER["email"], OTHER["password"])

    page = Page(profile(client, start=day(8), end=day(8)))

    assert "1" in page.texts
    assert "₹12.34" in page.texts
    assert "asha-only" in page.texts
    assert shown(page, seeded) == []


def test_demo_user_filter_excludes_other_users_expenses(client, seeded, day):
    create_other_user(client, [(12.34, "Other", day(8), "asha-only")])
    login(client, **DEMO)

    page = Page(profile(client, start=day(8), end=day(8)))

    assert "₹1,850.00" in page.texts
    assert "asha-only" not in page.texts
    assert "₹12.34" not in page.texts
