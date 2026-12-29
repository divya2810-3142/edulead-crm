"""Shared pytest fixtures."""
import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.db import get_db


@pytest.fixture
def app(tmp_path):
    """App with an admin, a counsellor, one course (fee 20000) and one enquiry."""
    application = create_app({"TESTING": True, "SECRET_KEY": "t",
                              "DATABASE": str(tmp_path / "test.db")})
    with application.app_context():
        conn = get_db()
        for uname, role in [("admin", "admin"), ("couns", "counsellor")]:
            conn.execute("INSERT INTO users(username,password_hash,role,name) VALUES(?,?,?,?)",
                         (uname, generate_password_hash("pass123"), role, uname.title()))
        conn.execute("INSERT INTO courses(name,fee) VALUES('JEE',20000)")
        conn.execute("INSERT INTO enquiries(name,phone,course_id,counsellor_id,created_on) "
                     "VALUES('Asha','9876543210',1,2,'2026-12-01')")
        conn.commit()
    return application


@pytest.fixture
def client(app):
    """Test client."""
    return app.test_client()
