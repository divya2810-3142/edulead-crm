"""Test cases TC-01 to TC-11 of the EduLead case study."""
from datetime import date, timedelta

from app.db import fee_summary, get_db


def login(client, user, password="pass123"):
    """Log in through the form."""
    return client.post("/login", data={"username": user, "password": password},
                       follow_redirects=True)


def scalar(app, sql):
    """Run a COUNT-style query."""
    with app.app_context():
        return get_db().execute(sql).fetchone()[0]


def admit(client):
    """Admit enquiry 1."""
    return client.post("/enquiries/1/admit", follow_redirects=True)


def test_tc01_valid_login(client):
    assert b"Counsellors" in login(client, "admin").data


def test_tc02_invalid_login(client):
    assert b"Invalid username or password" in login(client, "admin", "wrong").data


def test_tc03_counsellor_cannot_open_admin_page(client):
    login(client, "couns")
    assert client.get("/admin/courses").status_code == 403


def test_tc04_invalid_phone_rejected(client, app):
    login(client, "couns")
    resp = client.post("/enquiries", data={"name": "Ravi", "phone": "12345", "course_id": 1},
                       follow_redirects=True)
    assert b"exactly 10 digits" in resp.data
    assert scalar(app, "SELECT COUNT(*) FROM enquiries") == 1


def test_tc05_add_enquiry(client, app):
    login(client, "couns")
    client.post("/enquiries", data={"name": "Ravi", "phone": "9123456780", "course_id": 1})
    assert scalar(app, "SELECT COUNT(*) FROM enquiries") == 2


def test_tc06_followup_appears_on_dashboard(client):
    login(client, "couns")
    client.post("/enquiries/1/followups",
                data={"due_date": date.today().isoformat(), "note": "Call parent"})
    page = client.get("/").data
    assert b"Call parent" in page
    assert b"Follow-up" in client.get("/enquiries").data


def test_tc07_past_followup_rejected(client, app):
    login(client, "couns")
    past = (date.today() - timedelta(days=1)).isoformat()
    resp = client.post("/enquiries/1/followups", data={"due_date": past, "note": "x"},
                       follow_redirects=True)
    assert b"today or a future date" in resp.data
    assert scalar(app, "SELECT COUNT(*) FROM followups") == 0


def test_tc08_admission_uses_course_fee_once(client, app):
    login(client, "couns")
    admit(client)
    assert b"already admitted" in admit(client).data
    with app.app_context():
        assert fee_summary()[0]["total_fee"] == 20000
    assert scalar(app, "SELECT COUNT(*) FROM admissions") == 1


def test_tc09_payment_above_balance_rejected(client, app):
    login(client, "couns")
    admit(client)
    resp = client.post("/fees", data={"admission_id": 1, "amount": 25000, "mode": "UPI"},
                       follow_redirects=True)
    assert b"exceeds the pending balance" in resp.data
    assert scalar(app, "SELECT COUNT(*) FROM payments") == 0


def test_tc10_partial_payment_reduces_pending(client, app):
    login(client, "couns")
    admit(client)
    resp = client.post("/fees", data={"admission_id": 1, "amount": 5000, "mode": "Cash"},
                       follow_redirects=True)
    assert b"Receipt no. R0001" in resp.data
    with app.app_context():
        assert fee_summary()[0]["pending"] == 15000


def test_tc11_csv_export(client):
    login(client, "couns")
    admit(client)
    resp = client.get("/fees.csv")
    assert resp.mimetype == "text/csv" and b"Asha" in resp.data


def test_validations_and_admin_crud(client):
    login(client, "admin")
    client.post("/admin/courses", data={"name": "NEET", "fee": "0"})
    assert b"NEET" not in client.get("/admin/courses").data
    client.post("/admin/courses", data={"name": "NEET", "fee": "15000"})
    client.post("/admin/counsellors", data={"name": "C2", "username": "c2", "password": "x"})
    assert b"NEET" in client.get("/admin/courses").data
    assert b"C2" in client.get("/admin/counsellors").data
    assert client.post("/admin/delete/courses/1", follow_redirects=True).status_code == 200
    assert client.post("/admin/delete/bad/1").status_code == 404
    assert client.get("/enquiries/99/followups").status_code == 404
    resp = client.post("/fees", data={"admission_id": 9, "amount": 5, "mode": "Cash"},
                       follow_redirects=True)
    assert b"valid admission" in resp.data
    assert client.get("/").status_code == 200
