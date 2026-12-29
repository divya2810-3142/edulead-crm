"""Database helpers for EduLead."""
import sqlite3

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL, role TEXT NOT NULL, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS courses(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
  fee INTEGER NOT NULL CHECK(fee > 0));
CREATE TABLE IF NOT EXISTS enquiries(id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL,
  course_id INTEGER NOT NULL REFERENCES courses(id),
  counsellor_id INTEGER NOT NULL REFERENCES users(id),
  status TEXT NOT NULL DEFAULT 'New' CHECK(status IN ('New','Follow-up','Admitted')),
  created_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS followups(id INTEGER PRIMARY KEY,
  enquiry_id INTEGER NOT NULL REFERENCES enquiries(id) ON DELETE CASCADE,
  due_date TEXT NOT NULL, note TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS admissions(id INTEGER PRIMARY KEY,
  enquiry_id INTEGER UNIQUE NOT NULL REFERENCES enquiries(id),
  total_fee INTEGER NOT NULL, admitted_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY,
  admission_id INTEGER NOT NULL REFERENCES admissions(id),
  amount INTEGER NOT NULL CHECK(amount > 0), paid_on TEXT NOT NULL, mode TEXT NOT NULL);
"""


def get_db():
    """Return the per-request SQLite connection."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    """Close the connection at the end of the request."""
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    """Create all tables if they do not exist."""
    get_db().executescript(SCHEMA)


def fee_summary():
    """Total, paid and pending fee for every admission."""
    rows = get_db().execute(
        "SELECT a.id, e.name, e.phone, c.name AS course, a.total_fee, "
        "COALESCE(SUM(p.amount),0) AS paid FROM admissions a "
        "JOIN enquiries e ON e.id=a.enquiry_id JOIN courses c ON c.id=e.course_id "
        "LEFT JOIN payments p ON p.admission_id=a.id GROUP BY a.id ORDER BY a.id").fetchall()
    return [dict(r, pending=r["total_fee"] - r["paid"]) for r in rows]
