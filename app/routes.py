"""HTTP routes for EduLead."""
import csv
import io
import sqlite3
from datetime import date
from functools import wraps

from flask import (Blueprint, Response, abort, flash, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from .db import fee_summary, get_db

bp = Blueprint("edu", __name__)
STAFF = ("admin", "counsellor")
MODES = ("Cash", "UPI", "Card")


def login_required(*roles):
    """Allow only logged-in users, optionally restricted to the given roles."""
    def deco(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("edu.login"))
            if roles and session["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return deco


def _options(sql):
    return [(r[0], r[1]) for r in get_db().execute(sql)]


@bp.route("/login", methods=["GET", "POST"])
def login():
    """Role-based login (FR1)."""
    if request.method == "POST":
        user = get_db().execute("SELECT * FROM users WHERE username=?",
                                (request.form.get("username", "").strip(),)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session.update(user_id=user["id"], role=user["role"], name=user["name"])
            return redirect(url_for("edu.home"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")


@bp.route("/logout")
def logout():
    """Clear the session."""
    session.clear()
    return redirect(url_for("edu.login"))


@bp.route("/")
@login_required()
def home():
    """Dashboard with follow-up reminders that are due today or overdue (FR5)."""
    conn = get_db()
    today = date.today().isoformat()
    due = conn.execute(
        "SELECT f.id, f.due_date, f.note, e.name, e.phone FROM followups f "
        "JOIN enquiries e ON e.id=f.enquiry_id WHERE f.done=0 AND f.due_date<=? "
        "ORDER BY f.due_date", (today,)).fetchall()
    stats = {"Enquiries": conn.execute("SELECT COUNT(*) FROM enquiries").fetchone()[0],
             "Admissions": conn.execute("SELECT COUNT(*) FROM admissions").fetchone()[0],
             "Pending fees": sum(r["pending"] for r in fee_summary())}
    return render_template("home.html", due=due, stats=stats)


def _manage(title, table, list_sql, fields, save):
    """Generic list + add form used by the admin master-data pages."""
    endpoint = request.endpoint
    if request.method == "POST":
        values = {f[0]: request.form.get(f[0], "").strip() for f in fields}
        if not all(values.values()):
            flash("All fields are required.", "danger")
        else:
            try:
                save(get_db(), values)
                get_db().commit()
                flash("Saved successfully.", "success")
            except (sqlite3.IntegrityError, ValueError):
                get_db().rollback()
                flash("Duplicate or invalid entry (name/username exists or fee is not positive).",
                      "danger")
        return redirect(url_for(endpoint))
    rows = get_db().execute(list_sql).fetchall()
    return render_template("manage.html", title=title, table=table, fields=fields, rows=rows)


@bp.route("/admin/counsellors", methods=["GET", "POST"])
@login_required("admin")
def counsellors():
    """Manage counsellors (FR2)."""
    fields = [("name", "Name", "text"), ("username", "Username", "text"),
              ("password", "Password", "password")]
    return _manage("Counsellors", "users",
                   "SELECT id, name, username FROM users WHERE role='counsellor'", fields,
                   lambda conn, v: conn.execute(
                       "INSERT INTO users(username,password_hash,role,name) VALUES(?,?,'counsellor',?)",
                       (v["username"], generate_password_hash(v["password"]), v["name"])))


@bp.route("/admin/courses", methods=["GET", "POST"])
@login_required("admin")
def courses():
    """Manage courses and fees (FR3)."""
    fields = [("name", "Course name", "text"), ("fee", "Fee (Rs.)", "number")]
    return _manage("Courses", "courses", "SELECT id, name, fee FROM courses", fields,
                   lambda conn, v: conn.execute("INSERT INTO courses(name,fee) VALUES(?,?)",
                                                (v["name"], int(v["fee"]))))


@bp.route("/admin/delete/<table>/<int:row_id>", methods=["POST"])
@login_required("admin")
def delete(table, row_id):
    """Delete one master-data row (FR2, FR3)."""
    if table not in ("users", "courses"):
        abort(404)
    try:
        get_db().execute(f"DELETE FROM {table} WHERE id=?", (row_id,))  # table is whitelisted
        get_db().commit()
        flash("Deleted.", "success")
    except sqlite3.IntegrityError:
        get_db().rollback()
        flash("Cannot delete: record is in use.", "danger")
    return redirect(request.referrer or url_for("edu.home"))


@bp.route("/enquiries", methods=["GET", "POST"])
@login_required(*STAFF)
def enquiries():
    """Record and list student enquiries (FR4)."""
    conn = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        course_id = request.form.get("course_id", type=int)
        if not name or not course_id:
            flash("Name and course are required.", "danger")
        elif not (phone.isdigit() and len(phone) == 10):
            flash("Phone number must be exactly 10 digits.", "danger")
        else:
            try:
                conn.execute("INSERT INTO enquiries(name,phone,course_id,counsellor_id,created_on) "
                             "VALUES(?,?,?,?,?)",
                             (name, phone, course_id, session["user_id"], date.today().isoformat()))
                conn.commit()
                flash("Enquiry added.", "success")
            except sqlite3.IntegrityError:
                flash("Select a valid course.", "danger")
        return redirect(url_for("edu.enquiries"))
    rows = conn.execute("SELECT e.id, e.name, e.phone, c.name AS course, e.status, e.created_on "
                        "FROM enquiries e JOIN courses c ON c.id=e.course_id "
                        "ORDER BY e.id DESC").fetchall()
    return render_template("enquiries.html", rows=rows,
                           courses=_options("SELECT id, name FROM courses"))


@bp.route("/enquiries/<int:eid>/followups", methods=["GET", "POST"])
@login_required(*STAFF)
def followups(eid):
    """Schedule and list follow-ups of one enquiry (FR5)."""
    conn = get_db()
    enq = conn.execute("SELECT * FROM enquiries WHERE id=?", (eid,)).fetchone()
    if enq is None:
        abort(404)
    if request.method == "POST":
        due = request.form.get("due_date", "")
        note = request.form.get("note", "").strip()
        try:
            valid = date.fromisoformat(due) >= date.today()
        except ValueError:
            valid = False
        if not valid:
            flash("Follow-up date must be today or a future date.", "danger")
        elif not note:
            flash("Please add a note for the follow-up.", "danger")
        else:
            conn.execute("INSERT INTO followups(enquiry_id,due_date,note) VALUES(?,?,?)",
                         (eid, due, note))
            conn.execute("UPDATE enquiries SET status='Follow-up' WHERE id=? AND status='New'", (eid,))
            conn.commit()
            flash("Follow-up scheduled.", "success")
        return redirect(url_for("edu.followups", eid=eid))
    rows = conn.execute("SELECT * FROM followups WHERE enquiry_id=? ORDER BY due_date",
                        (eid,)).fetchall()
    return render_template("followups.html", enq=enq, rows=rows)


@bp.route("/followups/<int:fid>/done", methods=["POST"])
@login_required(*STAFF)
def followup_done(fid):
    """Mark a follow-up as done (FR6)."""
    get_db().execute("UPDATE followups SET done=1 WHERE id=?", (fid,))
    get_db().commit()
    flash("Follow-up marked as done.", "success")
    return redirect(request.referrer or url_for("edu.home"))


@bp.route("/enquiries/<int:eid>/admit", methods=["POST"])
@login_required(*STAFF)
def admit(eid):
    """Convert an enquiry into an admission with the course fee (FR7)."""
    conn = get_db()
    enq = conn.execute("SELECT e.id, e.status, c.fee FROM enquiries e "
                       "JOIN courses c ON c.id=e.course_id WHERE e.id=?", (eid,)).fetchone()
    if enq is None:
        abort(404)
    if enq["status"] == "Admitted":
        flash("This student is already admitted.", "danger")
    else:
        conn.execute("INSERT INTO admissions(enquiry_id,total_fee,admitted_on) VALUES(?,?,?)",
                     (eid, enq["fee"], date.today().isoformat()))
        conn.execute("UPDATE enquiries SET status='Admitted' WHERE id=?", (eid,))
        conn.execute("UPDATE followups SET done=1 WHERE enquiry_id=?", (eid,))
        conn.commit()
        flash("Admission confirmed.", "success")
    return redirect(url_for("edu.enquiries"))


@bp.route("/fees", methods=["GET", "POST"])
@login_required(*STAFF)
def fees():
    """Record fee payments and show pending fees (FR8, FR9)."""
    conn = get_db()
    summary = fee_summary()
    if request.method == "POST":
        row = next((r for r in summary if r["id"] == request.form.get("admission_id", type=int)),
                   None)
        amount = request.form.get("amount", type=int)
        mode = request.form.get("mode", "Cash")
        if row is None or mode not in MODES:
            flash("Select a valid admission and payment mode.", "danger")
        elif not amount or amount <= 0:
            flash("Amount must be a positive number.", "danger")
        elif amount > row["pending"]:
            flash(f"Amount exceeds the pending balance of Rs. {row['pending']}.", "danger")
        else:
            cur = conn.execute("INSERT INTO payments(admission_id,amount,paid_on,mode) "
                               "VALUES(?,?,?,?)",
                               (row["id"], amount, date.today().isoformat(), mode))
            conn.commit()
            flash(f"Payment recorded. Receipt no. R{cur.lastrowid:04d}", "success")
        return redirect(url_for("edu.fees"))
    return render_template("fees.html", rows=summary, modes=MODES)


@bp.route("/fees.csv")
@login_required(*STAFF)
def export_csv():
    """Download the fee report as CSV (FR9)."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Student", "Phone", "Course", "Total fee", "Paid", "Pending"])
    for r in fee_summary():
        writer.writerow([r["name"], r["phone"], r["course"], r["total_fee"], r["paid"], r["pending"]])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=fee_report.csv"})
