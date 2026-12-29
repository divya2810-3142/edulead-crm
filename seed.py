"""Demo data: python seed.py  (admin/admin123, counsellor1/counsel123)"""
from datetime import date, timedelta

from werkzeug.security import generate_password_hash

from app import create_app
from app.db import get_db


def main():
    """Insert sample users, courses, enquiries, follow-ups and a payment."""
    app = create_app()
    with app.app_context():
        conn = get_db()
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            print("Database already seeded.")
            return
        for uname, pwd, role, name in [("admin", "admin123", "admin", "Admin"),
                                       ("counsellor1", "counsel123", "counsellor", "Counsellor One")]:
            conn.execute("INSERT INTO users(username,password_hash,role,name) VALUES(?,?,?,?)",
                         (uname, generate_password_hash(pwd), role, name))
        conn.execute("INSERT INTO courses(name,fee) VALUES('JEE Foundation',30000),('NEET Crash',20000)")
        today = date.today()
        for i, (name, course) in enumerate([("Aarav Patil", 1), ("Sneha Shinde", 2), ("Rohan More", 1)], 1):
            conn.execute("INSERT INTO enquiries(name,phone,course_id,counsellor_id,created_on) "
                         "VALUES(?,?,?,2,?)", (name, f"98765432{i:02d}", course, today.isoformat()))
        conn.execute("INSERT INTO followups(enquiry_id,due_date,note) VALUES(2,?,'Call about fees')",
                     ((today - timedelta(days=1)).isoformat(),))
        conn.execute("INSERT INTO admissions(enquiry_id,total_fee,admitted_on) VALUES(1,30000,?)",
                     (today.isoformat(),))
        conn.execute("UPDATE enquiries SET status='Admitted' WHERE id=1")
        conn.execute("INSERT INTO payments(admission_id,amount,paid_on,mode) VALUES(1,10000,?,'UPI')",
                     (today.isoformat(),))
        conn.commit()
        print("Seeded.")


if __name__ == "__main__":
    main()
