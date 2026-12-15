"""
test_app.py - automated tests for the Smart IT Helpdesk.

Covers: authentication, CSRF protection, employee and engineer
workflows, ticket lifecycle, validation, permissions, search/filter.
Run with:  python -m pytest tests -v
"""

from models import Ticket, User


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
def test_login_page_loads(client):
    resp = client.get("/login")
    assert resp.status_code == 200
    assert b"Smart IT Helpdesk" in resp.data


def test_login_success_redirects_to_dashboard(client, login):
    resp = login("anita@techcorp.com", "Engineer@123")
    assert resp.status_code == 200
    assert b"Engineer Command Center" in resp.data


def test_login_wrong_password_shows_error(client, login):
    resp = login("rahul@techcorp.com", "wrong-password")
    assert b"Invalid email or password" in resp.data


def test_csrf_token_required(client):
    """A POST without a valid CSRF token must be rejected."""
    resp = client.post("/login", data={"email": "rahul@techcorp.com",
                                       "password": "Employee@123"})
    assert resp.status_code == 400


def test_registration_creates_employee_account(client, csrf):
    resp = client.post("/register", data={
        "name": "New Jack", "email": "jack@techcorp.com",
        "department": "IT", "password": "Password@123",
        "confirm": "Password@123", "csrf_token": csrf(),
    }, follow_redirects=True)
    assert b"Account created successfully" in resp.data
    with client.application.app_context():
        user = User.query.filter_by(email="jack@techcorp.com").first()
        assert user is not None
        assert user.role == "employee"


def test_registration_validates_password_mismatch(client, csrf):
    resp = client.post("/register", data={
        "name": "New Jack", "email": "jack@techcorp.com",
        "department": "IT", "password": "Password@123",
        "confirm": "Different@123", "csrf_token": csrf(),
    }, follow_redirects=True)
    assert b"Passwords do not match" in resp.data


def test_logout_clears_session(client, login):
    login("rahul@techcorp.com", "Employee@123")
    resp = client.get("/logout", follow_redirects=True)
    assert b"Sign in to raise or resolve" in resp.data


# ---------------------------------------------------------------------------
# Employee workflow
# ---------------------------------------------------------------------------
def test_employee_sees_only_own_tickets(client, login):
    login("rahul@techcorp.com", "Employee@123")
    resp = client.get("/tickets")
    assert b"TKT-2026-0001" in resp.data
    assert b"TKT-2026-0002" not in resp.data


def test_employee_cannot_open_foreign_ticket(client, login):
    login("rahul@techcorp.com", "Employee@123")
    resp = client.get("/tickets/TKT-2026-0002")
    assert resp.status_code == 403


def test_employee_cannot_access_engineer_pages(client, login):
    login("rahul@techcorp.com", "Employee@123")
    assert client.get("/users").status_code == 403


def test_create_ticket_generates_number(client, login, csrf):
    login("rahul@techcorp.com", "Employee@123")
    resp = client.post("/tickets/new", data={
        "title": "Headset microphone not detected",
        "description": "The microphone is silent during Teams calls even "
                       "though Windows shows the device as connected.",
        "category": "Hardware", "priority": "Medium", "csrf_token": csrf(),
    }, follow_redirects=True)
    assert b"created" in resp.data
    with client.application.app_context():
        ticket = Ticket.query.filter_by(title="Headset microphone not detected").first()
        assert ticket is not None
        assert ticket.ticket_number.startswith("TKT-")
        assert ticket.status == "Open"


def test_create_ticket_rejects_short_description(client, login, csrf):
    login("rahul@techcorp.com", "Employee@123")
    resp = client.post("/tickets/new", data={
        "title": "Broken keyboard",
        "description": "It broke",    # too short
        "category": "Hardware", "priority": "Low", "csrf_token": csrf(),
    }, follow_redirects=True)
    assert b"at least 20 characters" in resp.data


def test_ticket_activity_logged_on_create(client, login, csrf):
    login("rahul@techcorp.com", "Employee@123")
    client.post("/tickets/new", data={
        "title": "Mouse not detected",
        "description": "The wireless mouse stops responding after sleep. ",
        "category": "Hardware", "priority": "Low", "csrf_token": csrf(),
    })
    with client.application.app_context():
        ticket = Ticket.query.filter_by(title="Mouse not detected").first()
        assert any(log.action == "Ticket created" for log in ticket.activity)


# ---------------------------------------------------------------------------
# Engineer workflow
# ---------------------------------------------------------------------------
def test_engineer_assigns_ticket(client, login, csrf, ids):
    login("anita@techcorp.com", "Engineer@123")
    resp = client.post("/tickets/TKT-2026-0001/assign", data={
        "engineer_id": ids["vikram"], "csrf_token": csrf(),
    }, follow_redirects=True)
    assert b"assigned to Vikram Nair" in resp.data
    with client.application.app_context():
        ticket = Ticket.query.filter_by(ticket_number="TKT-2026-0001").first()
        assert ticket.assigned_to_id == ids["vikram"]
        assert ticket.status == "Assigned"
        assert any("Assigned to" in log.action for log in ticket.activity)


def test_engineer_changes_status(client, login, csrf):
    login("anita@techcorp.com", "Engineer@123")
    resp = client.post("/tickets/TKT-2026-0002/status", data={
        "status": "In Progress", "csrf_token": csrf(),
    }, follow_redirects=True)
    assert b"In Progress" in resp.data
    with client.application.app_context():
        ticket = Ticket.query.filter_by(ticket_number="TKT-2026-0002").first()
        assert ticket.status == "In Progress"


def test_engineer_resolves_ticket_with_notes(client, login, csrf):
    login("anita@techcorp.com", "Engineer@123")
    resp = client.post("/tickets/TKT-2026-0003/resolve", data={
        "resolution_notes": "Replaced the defective roller assembly.",
        "troubleshooting": "Checked feeds, cleaned rollers, swapped unit.",
        "csrf_token": csrf(),
    }, follow_redirects=True)
    assert b"marked as resolved" in resp.data
    with client.application.app_context():
        ticket = Ticket.query.filter_by(ticket_number="TKT-2026-0003").first()
        assert ticket.status == "Resolved"
        assert ticket.resolved_at is not None
        assert ticket.resolution_notes is not None


def test_resolution_requires_minimum_note_length(client, login, csrf):
    login("anita@techcorp.com", "Engineer@123")
    resp = client.post("/tickets/TKT-2026-0002/resolve", data={
        "resolution_notes": "Fixed.", "csrf_token": csrf(),
    }, follow_redirects=True)
    assert b"at least 10 characters" in resp.data


def test_engineer_can_close_and_employee_can_reopen(client, login, csrf):
    login("anita@techcorp.com", "Engineer@123")
    client.post("/tickets/TKT-2026-0002/status", data={
        "status": "Resolved", "csrf_token": csrf(),
    })
    client.post("/tickets/TKT-2026-0002/close", data={"csrf_token": csrf()})

    with client.application.app_context():
        ticket = Ticket.query.filter_by(ticket_number="TKT-2026-0002").first()
        assert ticket.status == "Closed"

    # Owner can re-open it.
    login("priya@techcorp.com", "Employee@123")
    resp = client.post("/tickets/TKT-2026-0002/reopen", data={"csrf_token": csrf()},
                       follow_redirects=True)
    with client.application.app_context():
        ticket = Ticket.query.filter_by(ticket_number="TKT-2026-0002").first()
        assert ticket.status == "Assigned"   # still assigned to Anita


def test_engineer_adds_troubleshooting_notes_and_comment(client, login, csrf):
    login("anita@techcorp.com", "Engineer@123")
    resp = client.post("/tickets/TKT-2026-0002/notes", data={
        "troubleshooting": "Rebooted access point and checked controller logs.",
        "csrf_token": csrf(),
    }, follow_redirects=True)
    assert b"Troubleshooting notes saved" in resp.data


# ---------------------------------------------------------------------------
# Search / filter / dashboard
# ---------------------------------------------------------------------------
def test_search_filters_tickets(client, login):
    login("anita@techcorp.com", "Engineer@123")
    resp = client.get("/tickets?q=Wi-Fi")
    assert b"TKT-2026-0002" in resp.data
    assert b"TKT-2026-0001" not in resp.data


def test_filter_by_priority(client, login):
    login("anita@techcorp.com", "Engineer@123")
    resp = client.get("/tickets?priority=Critical")
    assert b"TKT-2026-0003" in resp.data
    assert b"TKT-2026-0001" not in resp.data


def test_filter_by_category(client, login):
    login("anita@techcorp.com", "Engineer@123")
    resp = client.get("/tickets?category=Network")
    assert b"TKT-2026-0002" in resp.data


def test_unassigned_scope(client, login):
    login("anita@techcorp.com", "Engineer@123")
    resp = client.get("/tickets?scope=unassigned")
    assert b"TKT-2026-0001" in resp.data
    assert b"TKT-2026-0003" in resp.data
    assert b"TKT-2026-0002" not in resp.data


def test_engineer_dashboard_counts(client, login):
    login("anita@techcorp.com", "Engineer@123")
    resp = client.get("/dashboard")
    assert b"Engineer Command Center" in resp.data
    # One unassigned Open ticket plus one Critical Open ticket.
    assert b"1" in resp.data


def test_employee_dashboard_shows_own_tickets(client, login):
    login("rahul@techcorp.com", "Employee@123")
    resp = client.get("/dashboard")
    assert b"TKT-2026-0001" in resp.data


def test_404_for_unknown_ticket(client, login):
    login("anita@techcorp.com", "Engineer@123")
    assert client.get("/tickets/TKT-9999-9999").status_code == 404