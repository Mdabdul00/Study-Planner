import sqlite3
from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.security import check_password_hash, generate_password_hash
from helpers import login_required

app = Flask(__name__)
app.secret_key = "change_this_secret_key"


def get_db():
    conn = sqlite3.connect("study.db")
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    if session.get("user_id"):
        return redirect("/dashboard")
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        if not username or not password or not confirmation:
            flash("Must provide username and password")
            return render_template("register.html")

        if password != confirmation:
            flash("Passwords do not match")
            return render_template("register.html")
        
        if len(password) < 8:
            flash("Password must be at least 8 characters long.")
            return render_template("register.html")

        hash_pw = generate_password_hash(password)

        conn = get_db()
        cur = conn.cursor()

        try:
            cur.execute(
                "INSERT INTO users (username, hash) VALUES (?, ?)",
                (username, hash_pw),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            flash("Username already taken")
            conn.close()
            return render_template("register.html")

        user_id = cur.lastrowid
        conn.close()
        session["user_id"] = user_id
        return redirect("/dashboard")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if not username or not password:
            flash("Must provide username and password")
            return render_template("login.html")

        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cur.fetchone()
        conn.close()

        if user is None or not check_password_hash(user["hash"], password):
            flash("Invalid username or password")
            return render_template("login.html")

        session["user_id"] = user["id"]
        return redirect("/dashboard")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    cur = conn.cursor()

    user_id = session["user_id"]

    
   # Subjects with total and weekly minutes
    cur.execute(
        "SELECT s.id, s.name, s.description, s.weekly_target, "
        "IFNULL(SUM(sess.duration_minutes), 0) as total_minutes, "
        "IFNULL(SUM(CASE WHEN sess.date >= date('now', '-6 days') THEN sess.duration_minutes END), 0) "
        "AS week_minutes "
        "FROM subjects s "
        "LEFT JOIN sessions sess ON s.id = sess.subject_id AND s.user_id = sess.user_id "
        "WHERE s.user_id = ? "
        "GROUP BY s.id, s.name, s.description, s.weekly_target "
        "ORDER BY s.name",
        (user_id,),
    )
    subjects = cur.fetchall()

    # Recent sessions
    cur.execute(
        "SELECT sess.id, sess.date, s.name, sess.duration_minutes, sess.type, sess.notes "
        "FROM sessions sess "
        "JOIN subjects s ON sess.subject_id = s.id "
        "WHERE sess.user_id = ? "
        "ORDER BY sess.date DESC LIMIT 20",
        (user_id,),
    )
    recent_sessions = cur.fetchall()

    # Total minutes in last 7 days
    cur.execute(
        "SELECT IFNULL(SUM(duration_minutes), 0) AS total_week "
        "FROM sessions "
        "WHERE user_id = ? AND date >= date('now', '-6 days')",
        (user_id,),
    )
    total_week = cur.fetchone()["total_week"]

    # Total number of sessions
    cur.execute(
        "SELECT COUNT(*) AS session_count FROM sessions WHERE user_id = ?",
        (user_id,),
    )
    session_count = cur.fetchone()["session_count"]

    # Total minutes today
    cur.execute(
        "SELECT IFNULL(SUM(duration_minutes), 0) AS total_today "
        "FROM sessions "
        "WHERE user_id = ? AND date = date('now')",
        (user_id,),
    )
    total_today = cur.fetchone()["total_today"]

    # Most studied subject in last 7 days
    cur.execute(
        "SELECT s.name, IFNULL(SUM(sess.duration_minutes), 0) AS minutes "
        "FROM subjects s "
        "LEFT JOIN sessions sess ON s.id = sess.subject_id "
        "AND sess.user_id = s.user_id "
        "AND sess.date >= date('now', '-6 days') "
        "WHERE s.user_id = ? "
        "GROUP BY s.id, s.name "
        "ORDER BY minutes DESC "
        "LIMIT 1",
        (user_id,),
    )
    row = cur.fetchone()
    top_subject_name = row["name"] if row and row["minutes"] > 0 else None
    top_subject_minutes = row["minutes"] if row else 0

    conn.close()
    return render_template(
        "dashboard.html",
        subjects=subjects,
        recent_sessions=recent_sessions,
        total_week=total_week,
        session_count=session_count,
        total_today=total_today,
        top_subject_name=top_subject_name,
        top_subject_minutes=top_subject_minutes,
    )

@app.route("/subject/add", methods=["GET", "POST"])
@login_required
def add_subject():
    if request.method == "POST":
        name = request.form.get("name")
        description = request.form.get("description")

        if not name:
            flash("Subject name required")
            return render_template("add_subject.html")

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO subjects (user_id, name, description) VALUES (?, ?, ?)",
            (session["user_id"], name, description),
        )
        conn.commit()
        conn.close()
        return redirect("/dashboard")

    return render_template("add_subject.html")
@app.route("/subject/edit/<int:subject_id>", methods=["GET", "POST"])
@login_required
def edit_subject(subject_id):
    conn = get_db()
    cur = conn.cursor()

    # Ensure subject belongs to current user
    cur.execute(
        "SELECT * FROM subjects WHERE id = ? AND user_id = ?",
        (subject_id, session["user_id"]),
    )
    subject = cur.fetchone()
    if subject is None:
        conn.close()
        flash("Subject not found.")
        return redirect("/dashboard")

    if request.method == "POST":
        name = request.form.get("name")
        description = request.form.get("description")
        weekly_target = request.form.get("weekly_target") or "0"

        if not name:
            flash("Subject name required")
            conn.close()
            return render_template("edit_subject.html", subject=subject)

        try:
            weekly_target_int = int(weekly_target)
            if weekly_target_int < 0:
                raise ValueError
        except ValueError:
            flash("Weekly target must be a non-negative integer.")
            conn.close()
            return render_template("edit_subject.html", subject=subject)

        # Prevent duplicate name for same user (excluding current subject)
        cur.execute(
            "SELECT 1 FROM subjects WHERE user_id = ? AND name = ? AND id != ?",
            (session["user_id"], name, subject_id),
        )
        if cur.fetchone():
            flash("You already have a subject with that name.")
            conn.close()
            return render_template("edit_subject.html", subject=subject)

        cur.execute(
            "UPDATE subjects SET name = ?, description = ?, weekly_target = ? "
            "WHERE id = ? AND user_id = ?",
            (name, description, weekly_target_int, subject_id, session["user_id"]),
        )
        conn.commit()
        conn.close()
        flash("Subject updated.")
        return redirect("/dashboard")

    conn.close()
    return render_template("edit_subject.html", subject=subject)


@app.route("/subject/delete/<int:subject_id>", methods=["POST"])
@login_required
def delete_subject(subject_id):
    conn = get_db()
    cur = conn.cursor()

    # Delete sessions first (foreign key)
    cur.execute(
        "DELETE FROM sessions WHERE subject_id = ? AND user_id = ?",
        (subject_id, session["user_id"]),
    )
    cur.execute(
        "DELETE FROM subjects WHERE id = ? AND user_id = ?",
        (subject_id, session["user_id"]),
    )
    conn.commit()
    conn.close()
    flash("Subject and its sessions deleted.")
    return redirect("/dashboard")


@app.route("/session/add", methods=["GET", "POST"])
@login_required
def add_session():
    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        "SELECT id, name FROM subjects WHERE user_id = ? ORDER BY name",
        (session["user_id"],),
    )
    subjects = cur.fetchall()

    if request.method == "POST":
        subject_id = request.form.get("subject_id")
        date = request.form.get("date")
        duration = request.form.get("duration")
        notes = request.form.get("notes")
        sess_type = request.form.get("type")

        if not subject_id or not date or not duration:
            flash("Subject, date, and duration are required")
            conn.close()
            return render_template("add_session.html", subjects=subjects)
        
        from datetime import date as dt_date
        try:
            # Expecting date in format YYYY-MM-DD from the form
            year, month, day = map(int, date.split("-"))
            session_date = dt_date(year, month, day)

            # Optional rule: do not allow future dates
            if session_date > dt_date.today():
                flash("Date cannot be in the future.")
                conn.close()
                return render_template("add_session.html", subjects=subjects)
        except ValueError:
            # If the date string cannot be parsed
            flash("Invalid date format.")
            conn.close()
            return render_template("add_session.html", subjects=subjects)

        try:
            duration_minutes = int(duration)
            if duration_minutes <= 0:
                raise ValueError
        except ValueError:
            flash("Duration must be a positive integer")
            conn.close()
            return render_template("add_session.html", subjects=subjects)

        cur.execute(
            "INSERT INTO sessions (user_id, subject_id, date, duration_minutes, type, notes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (session["user_id"], subject_id, date, duration_minutes, sess_type, notes),
        )
        conn.commit()
        conn.close()
        return redirect("/dashboard")

    conn.close()
    return render_template("add_session.html", subjects=subjects)

@app.route("/session/edit/<int:session_id>", methods=["GET", "POST"])
@login_required
def edit_session(session_id):
    conn = get_db()
    cur = conn.cursor()

    # Get session and ensure it belongs to user
    cur.execute(
        "SELECT * FROM sessions WHERE id = ? AND user_id = ?",
        (session_id, session["user_id"]),
    )
    sess = cur.fetchone()
    if sess is None:
        conn.close()
        flash("Session not found.")
        return redirect("/dashboard")

    # Get subjects for dropdown
    cur.execute(
        "SELECT id, name FROM subjects WHERE user_id = ? ORDER BY name",
        (session["user_id"],),
    )
    subjects = cur.fetchall()

    if request.method == "POST":
        subject_id = request.form.get("subject_id")
        date = request.form.get("date")
        duration = request.form.get("duration")
        notes = request.form.get("notes")
        sess_type = request.form.get("type")

        if not subject_id or not date or not duration:
            flash("Subject, date, and duration are required")
            conn.close()
            return render_template("edit_session.html", sess=sess, subjects=subjects)

        from datetime import date as dt_date
        try:
            year, month, day = map(int, date.split("-"))
            session_date = dt_date(year, month, day)
            if session_date > dt_date.today():
                flash("Date cannot be in the future.")
                conn.close()
                return render_template("edit_session.html", sess=sess, subjects=subjects)
        except ValueError:
            flash("Invalid date format.")
            conn.close()
            return render_template("edit_session.html", sess=sess, subjects=subjects)

        try:
            duration_minutes = int(duration)
            if duration_minutes <= 0:
                raise ValueError
        except ValueError:
            flash("Duration must be a positive integer")
            conn.close()
            return render_template("edit_session.html", sess=sess, subjects=subjects)

        cur.execute(
            "UPDATE sessions SET subject_id = ?, date = ?, duration_minutes = ?, type = ?, notes = ? "
            "WHERE id = ? AND user_id = ?",
            (subject_id, date, duration_minutes, sess_type, notes, session_id, session["user_id"]),
        )
        conn.commit()
        conn.close()
        flash("Session updated.")
        return redirect("/dashboard")

    conn.close()
    return render_template("edit_session.html", sess=sess, subjects=subjects)


@app.route("/session/delete/<int:session_id>", methods=["POST"])
@login_required
def delete_session(session_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM sessions WHERE id = ? AND user_id = ?",
        (session_id, session["user_id"]),
    )
    conn.commit()
    conn.close()
    flash("Session deleted.")
    return redirect("/dashboard")


if __name__ == "__main__":
    app.run(debug=True)