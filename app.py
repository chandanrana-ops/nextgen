from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
from pathlib import Path
from datetime import datetime
import os
from apscheduler.schedulers.background import BackgroundScheduler
import smtplib
from email.mime.text import MIMEText
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "assignment_reminder.db"

app = Flask(__name__)
app.secret_key = os.environ.get("APP_SECRET_KEY", "dev-secret-key")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    conn = get_conn()
    row = conn.execute("SELECT id, name, email FROM users WHERE id=?", (uid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def login_required(fn):
    from functools import wraps

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please login first")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


@app.context_processor
def inject_user():
    return {"user": current_user()}


def init_db():
    conn = get_conn()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            course TEXT,
            due_date TEXT,
            remind_at TEXT,
            email TEXT,
            reminder_sent INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    cols = conn.execute("PRAGMA table_info(assignments)").fetchall()
    names = [c[1] for c in cols]
    if "user_id" not in names:
        conn.execute("ALTER TABLE assignments ADD COLUMN user_id INTEGER")
    conn.commit()
    conn.close()


def parse_dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except Exception:
        return None


@app.route("/signup", methods=["GET", "POST"], endpoint="signup")
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not email or not password:
            flash("Email and password required")
            return redirect(url_for("signup"))
        conn = get_conn()
        exists = conn.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone()
        if exists:
            conn.close()
            flash("Email already registered")
            return redirect(url_for("signup"))
        now = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO users(name, email, password_hash, created_at) VALUES(?,?,?,?)",
            (name or None, email, generate_password_hash(password), now),
        )
        uid = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0]
        conn.commit()
        conn.close()
        session["user_id"] = uid
        flash("Account created")
        return redirect(url_for("index"))
    return render_template("signup.html", user=current_user())


@app.route("/login", methods=["GET", "POST"], endpoint="login")
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        conn = get_conn()
        row = conn.execute("SELECT id, password_hash FROM users WHERE email=?", (email,)).fetchone()
        conn.close()
        if not row or not check_password_hash(row["password_hash"], password):
            flash("Invalid email or password")
            return redirect(url_for("login"))
        session["user_id"] = row["id"]
        flash("Logged in")
        return redirect(url_for("index"))
    return render_template("login.html", user=current_user())


@app.route("/logout", endpoint="logout")
def logout():
    session.pop("user_id", None)
    flash("Logged out")
    return redirect(url_for("login"))

 
@app.route("/")
@login_required
def index():
    conn = get_conn()
    q = request.args.get("q", "").strip()
    course = request.args.get("course", "").strip()
    params = [session["user_id"]]
    where = ["user_id=?"]
    if q:
        where.append("title LIKE ?")
        params.append(f"%{q}%")
    if course:
        where.append("course=?")
        params.append(course)
    sql = f"SELECT * FROM assignments WHERE {' AND '.join(where)} ORDER BY due_date IS NULL, due_date"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    assignments = [dict(r) for r in rows]
    return render_template("index.html", assignments=assignments, q=q, course=course, user=current_user())


@app.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        course = request.form.get("course", "").strip()
        due_date = request.form.get("due_date")
        remind_at = request.form.get("remind_at")
        email = request.form.get("email", "").strip()
        if not title:
            flash("Title is required")
            return redirect(url_for("add"))
        now = datetime.now().isoformat(timespec="seconds")
        conn = get_conn()
        conn.execute(
            """
            INSERT INTO assignments(title, description, course, due_date, remind_at, email, reminder_sent, created_at, updated_at, user_id)
            VALUES(?,?,?,?,?,?,0,?,?,?)
            """,
            (
                title,
                description or None,
                course or None,
                parse_dt(due_date).isoformat(timespec="seconds") if parse_dt(due_date) else None,
                parse_dt(remind_at).isoformat(timespec="seconds") if parse_dt(remind_at) else None,
                email or None,
                now,
                now,
                session["user_id"],
            ),
        )
        conn.commit()
        conn.close()
        flash("Assignment added")
        return redirect(url_for("index"))
    return render_template("form.html", assignment=None, user=current_user())


@app.route("/edit/<int:aid>", methods=["GET", "POST"])
@login_required
def edit(aid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM assignments WHERE id=? AND user_id=?", (aid, session["user_id"]))
    row = row.fetchone()
    if not row:
        conn.close()
        flash("Not found")
        return redirect(url_for("index"))
    assignment = dict(row)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        course = request.form.get("course", "").strip()
        due_date = request.form.get("due_date")
        remind_at = request.form.get("remind_at")
        email = request.form.get("email", "").strip()
        if not title:
            flash("Title is required")
            conn.close()
            return redirect(url_for("edit", aid=aid))
        new_due = parse_dt(due_date)
        new_remind = parse_dt(remind_at)
        prev_remind = parse_dt(assignment.get("remind_at"))
        reset_flag = 0
        if new_remind and (prev_remind is None or new_remind != prev_remind):
            reset_flag = 0
        elif not new_remind:
            reset_flag = assignment.get("reminder_sent", 0)
        now = datetime.now().isoformat(timespec="seconds")
        conn.execute(
            """
            UPDATE assignments
            SET title=?, description=?, course=?, due_date=?, remind_at=?, email=?, reminder_sent=?, updated_at=?
            WHERE id=?
            """,
            (
                title,
                description or None,
                course or None,
                new_due.isoformat(timespec="seconds") if new_due else None,
                new_remind.isoformat(timespec="seconds") if new_remind else None,
                email or None,
                reset_flag,
                now,
                aid,
            ),
        )
        conn.commit()
        conn.close()
        flash("Assignment updated")
        return redirect(url_for("index"))
    conn.close()
    return render_template("form.html", assignment=assignment, user=current_user())


@app.route("/delete/<int:aid>", methods=["POST"])
@login_required
def delete(aid):
    conn = get_conn()
    conn.execute("DELETE FROM assignments WHERE id=? AND user_id=?", (aid, session["user_id"]))
    conn.commit()
    conn.close()
    flash("Assignment deleted")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()

    def process_due_reminders():
        conn = get_conn()
        now = datetime.now().isoformat(timespec="seconds")
        rows = conn.execute(
            """
            SELECT a.id, a.title, COALESCE(a.email, u.email) AS email
            FROM assignments a
            LEFT JOIN users u ON u.id = a.user_id
            WHERE a.remind_at IS NOT NULL AND a.reminder_sent=0 AND a.remind_at<=?
            """,
            (now,),
        ).fetchall()
        ids = [r["id"] for r in rows]
        for r in rows:
            print(f"Reminder: {r['title']}")
            if r["email"] and os.environ.get("REMINDER_EMAIL_ENABLED", "0") == "1":
                try:
                    smtp_server = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
                    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
                    smtp_user = os.environ.get("SMTP_USER")
                    smtp_pass = os.environ.get("SMTP_PASSWORD")
                    use_tls = os.environ.get("SMTP_TLS", "1") == "1"
                    msg = MIMEText(f"Reminder: {r['title']}")
                    msg["Subject"] = "Assignment Reminder"
                    msg["From"] = smtp_user if smtp_user else "noreply@example"
                    msg["To"] = r["email"]
                    s = smtplib.SMTP(smtp_server, smtp_port, timeout=15)
                    if use_tls:
                        s.starttls()
                    if smtp_user and smtp_pass:
                        s.login(smtp_user, smtp_pass)
                    s.sendmail(msg["From"], [r["email"]], msg.as_string())
                    s.quit()
                    print(f"Email sent to {r['email']}")
                except Exception as e:
                    print(f"Email failed: {e}")
        if ids:
            conn.execute(
                f"UPDATE assignments SET reminder_sent=1, updated_at=? WHERE id IN ({','.join(['?']*len(ids))})",
                [now] + ids,
            )
            conn.commit()
        conn.close()

    scheduler = BackgroundScheduler()
    scheduler.add_job(process_due_reminders, "interval", seconds=60, id="reminders")
    scheduler.start()
    try:
        app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
    finally:
        scheduler.shutdown(wait=False)