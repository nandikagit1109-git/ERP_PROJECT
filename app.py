from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "psit_secret_key_2024"

def get_db():
    return sqlite3.connect("database.db")

def get_day():
    return datetime.now().strftime("%A")

def get_date():
    return datetime.now().strftime("%Y-%m-%d")

# ══════════════════════════════════════════
#  LOGIN PAGE
# ══════════════════════════════════════════
@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        role     = request.form["role"]
        db = get_db()

        if role == "student":
            user = db.execute(
                "SELECT * FROM students WHERE roll=? AND password=?",
                (username, password)
            ).fetchone()
            if user:
                session["roll"] = user[2]
                session["name"] = user[1]
                session["role"] = "student"
                return redirect("/student/dashboard")

        elif role == "teacher":
            user = db.execute(
                "SELECT * FROM teachers WHERE username=? AND password=?",
                (username, password)
            ).fetchone()
            if user:
                session["teacher_name"] = user[1]
                session["username"]     = user[2]
                session["role"]         = "teacher"
                return redirect("/teacher/dashboard")

        elif role == "admin":
            user = db.execute(
                "SELECT * FROM admin WHERE username=? AND password=?",
                (username, password)
            ).fetchone()
            if user:
                session["username"] = username
                session["role"]     = "admin"
                return redirect("/admin/dashboard")

        error = "❌ Wrong credentials! Please try again."
    return render_template("login.html", error=error)


# ══════════════════════════════════════════
#  STUDENT ROUTES
# ══════════════════════════════════════════
@app.route("/student/dashboard")
def student_dashboard():
    if session.get("role") != "student":
        return redirect("/")
    db = get_db()
    pending = db.execute(
        "SELECT COUNT(*) FROM student_requests WHERE roll=? AND status='pending'",
        (session["roll"],)
    ).fetchone()[0]
    return render_template("student/dashboard.html", name=session["name"], pending=pending)

@app.route("/student/attendance")
def student_attendance():
    if session.get("role") != "student":
        return redirect("/")
    db   = get_db()
    roll = session["roll"]

    records = db.execute(
        "SELECT date, lecture_no, status, teacher FROM attendance WHERE roll=? ORDER BY date DESC, lecture_no ASC",
        (roll,)
    ).fetchall()

    total   = len(records)
    absent  = sum(1 for r in records if r[2] == "Absent")
    percent = round(((total - absent) / total * 100), 2) if total > 0 else 0

    return render_template("student/attendance.html",
                           name=session["name"],
                           records=records,
                           total=total,
                           absent=absent,
                           present=total - absent,
                           percent=percent)

@app.route("/student/timetable")
def student_timetable():
    if session.get("role") != "student":
        return redirect("/")
    db = get_db()
    timetable = {}
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    for day in days:
        lectures = db.execute(
            "SELECT lecture_no, subject, teacher_name FROM timetable WHERE day=? ORDER BY lecture_no",
            (day,)
        ).fetchall()
        timetable[day] = lectures
    return render_template("student/timetable.html",
                           name=session["name"],
                           timetable=timetable,
                           days=days)

@app.route("/student/requests", methods=["GET", "POST"])
def student_requests():
    if session.get("role") != "student":
        return redirect("/")

    db      = get_db()
    roll    = session["roll"]
    name    = session["name"]
    message = None
    error   = None

    if request.method == "POST":
        req_type    = request.form["type"]
        date        = request.form["date"]
        lecture_nos = request.form.getlist("lecture_nos")
        reason      = request.form["reason"]

        if not lecture_nos:
            error = "❌ Please select at least one lecture!"
        else:
            lectures_str = ",".join(lecture_nos)
            db.execute(
                """INSERT INTO student_requests (roll, name, type, date, lecture_nos, reason, status, created_at)
                   VALUES (?,?,?,?,?,?,'pending',?)""",
                (roll, name, req_type, date, lectures_str, reason, datetime.now().strftime("%Y-%m-%d %H:%M"))
            )
            db.commit()
            message = "✅ Request submitted successfully!"

    my_requests = db.execute(
        "SELECT * FROM student_requests WHERE roll=? ORDER BY created_at DESC",
        (roll,)
    ).fetchall()

    return render_template("student/request.html",
                           name=name,
                           my_requests=my_requests,
                           message=message,
                           error=error)


# ══════════════════════════════════════════
#  TEACHER ROUTES
# ══════════════════════════════════════════
@app.route("/teacher/dashboard")
def teacher_dashboard():
    if session.get("role") != "teacher":
        return redirect("/")
    db = get_db()
    pending = db.execute(
        "SELECT COUNT(*) FROM student_requests WHERE status='pending'"
    ).fetchone()[0]
    return render_template("teacher/dashboard.html",
                           name=session["teacher_name"],
                           pending=pending)

@app.route("/teacher/my_schedule")
def teacher_schedule():
    if session.get("role") != "teacher":
        return redirect("/")
    db      = get_db()
    teacher = session["teacher_name"]
    days    = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    schedule = {}
    for day in days:
        lectures = db.execute(
            "SELECT lecture_no, subject FROM timetable WHERE day=? AND teacher_name=? ORDER BY lecture_no",
            (day, teacher)
        ).fetchall()
        schedule[day] = lectures
    today = get_day()
    return render_template("teacher/my_schedule.html",
                           name=teacher,
                           schedule=schedule,
                           days=days,
                           today=today)

@app.route("/teacher/mark_attendance", methods=["GET", "POST"])
def mark_attendance():
    if session.get("role") != "teacher":
        return redirect("/")

    db      = get_db()
    teacher = session["teacher_name"]
    today   = get_day()
    date    = get_date()

    lectures = db.execute(
        "SELECT lecture_no, subject FROM timetable WHERE day=? AND teacher_name=?",
        (today, teacher)
    ).fetchall()

    students = db.execute("SELECT name, roll FROM students ORDER BY roll").fetchall()

    if request.method == "POST":
        lecture_no = request.form["lecture_no"]
        db.execute(
            "DELETE FROM attendance WHERE date=? AND lecture_no=? AND teacher=?",
            (date, lecture_no, teacher)
        )
        for student in students:
            roll   = student[1]
            status = request.form.get(f"status_{roll}", "Absent")
            db.execute(
                "INSERT INTO attendance (roll, date, lecture_no, status, teacher) VALUES (?,?,?,?,?)",
                (roll, date, lecture_no, status, teacher)
            )
        db.commit()
        return redirect("/teacher/view_attendance")

    return render_template("teacher/mark_attendance.html",
                           name=teacher,
                           lectures=lectures,
                           students=students,
                           today=today,
                           date=date)

@app.route("/teacher/view_attendance")
def teacher_view_attendance():
    if session.get("role") != "teacher":
        return redirect("/")

    db      = get_db()
    teacher = session["teacher_name"]

    records = db.execute(
        """SELECT a.date, a.lecture_no, a.roll, s.name, a.status
           FROM attendance a
           JOIN students s ON a.roll = s.roll
           WHERE a.teacher=?
           ORDER BY a.date DESC, a.lecture_no ASC""",
        (teacher,)
    ).fetchall()

    return render_template("teacher/view_attendance.html",
                           name=teacher,
                           records=records)

@app.route("/teacher/edit_attendance", methods=["GET", "POST"])
def teacher_edit_attendance():
    if session.get("role") != "teacher":
        return redirect("/")

    db       = get_db()
    teacher  = session["teacher_name"]
    students = db.execute("SELECT name, roll FROM students ORDER BY roll").fetchall()
    message  = None
    records  = []
    selected_roll = request.args.get("roll", "")
    sel_name = ""

    if selected_roll:
        records = db.execute(
            """SELECT a.id, a.date, a.lecture_no, a.status
               FROM attendance a
               WHERE a.roll=? AND a.teacher=?
               ORDER BY a.date DESC, a.lecture_no ASC""",
            (selected_roll, teacher)
        ).fetchall()
        student = db.execute("SELECT name FROM students WHERE roll=?", (selected_roll,)).fetchone()
        if student:
            sel_name = student[0]

    if request.method == "POST":
        att_id     = request.form["att_id"]
        new_status = request.form["new_status"]
        db.execute("UPDATE attendance SET status=? WHERE id=?", (new_status, att_id))
        db.commit()
        message = "✅ Attendance updated!"
        selected_roll = request.form.get("roll", "")
        if selected_roll:
            records = db.execute(
                """SELECT a.id, a.date, a.lecture_no, a.status
                   FROM attendance a
                   WHERE a.roll=? AND a.teacher=?
                   ORDER BY a.date DESC, a.lecture_no ASC""",
                (selected_roll, teacher)
            ).fetchall()
            student = db.execute("SELECT name FROM students WHERE roll=?", (selected_roll,)).fetchone()
            if student:
                sel_name = student[0]

    return render_template("teacher/edit_attendance.html",
                           name=teacher,
                           students=students,
                           records=records,
                           selected_roll=selected_roll,
                           sel_name=sel_name,
                           message=message)

@app.route("/teacher/edit_student", methods=["GET", "POST"])
def edit_student():
    if session.get("role") != "teacher":
        return redirect("/")

    db       = get_db()
    students = db.execute("SELECT * FROM students ORDER BY roll").fetchall()
    message  = None

    if request.method == "POST":
        student_id = request.form["student_id"]
        name       = request.form["name"]
        roll       = request.form["roll"]
        password   = request.form["password"]
        db.execute(
            "UPDATE students SET name=?, roll=?, password=? WHERE id=?",
            (name, roll, password, student_id)
        )
        db.commit()
        message  = "✅ Student updated successfully!"
        students = db.execute("SELECT * FROM students ORDER BY roll").fetchall()

    return render_template("teacher/edit_student.html",
                           name=session["teacher_name"],
                           students=students,
                           message=message)

@app.route("/teacher/student_requests", methods=["GET", "POST"])
def teacher_student_requests():
    if session.get("role") != "teacher":
        return redirect("/")

    db      = get_db()
    message = None

    if request.method == "POST":
        req_id  = request.form["req_id"]
        action  = request.form["action"]
        remark  = request.form.get("remark", "")
        db.execute(
            "UPDATE student_requests SET status=?, teacher_remark=? WHERE id=?",
            (action, remark, req_id)
        )
        if action == "approved":
            req = db.execute(
                "SELECT roll, date, lecture_nos FROM student_requests WHERE id=?", (req_id,)
            ).fetchone()
            if req:
                roll, date, lec_str = req
                for lec in lec_str.split(","):
                    db.execute(
                        "UPDATE attendance SET status='Present' WHERE roll=? AND date=? AND lecture_no=?",
                        (roll, date, lec.strip())
                    )
        db.commit()
        message = f"✅ Request {action}!"

    requests = db.execute(
        "SELECT * FROM student_requests ORDER BY created_at DESC"
    ).fetchall()

    return render_template("teacher/student_request.html",
                           name=session["teacher_name"],
                           requests=requests,
                           message=message)


# ══════════════════════════════════════════
#  ADMIN ROUTES
# ══════════════════════════════════════════
@app.route("/admin/dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect("/")
    db      = get_db()
    students = db.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    teachers = db.execute("SELECT COUNT(*) FROM teachers").fetchone()[0]
    pending  = db.execute("SELECT COUNT(*) FROM student_requests WHERE status='pending'").fetchone()[0]
    return render_template("admin/dashboard.html",
                           students=students,
                           teachers=teachers,
                           pending=pending)

@app.route("/admin/add_student", methods=["GET", "POST"])
def add_student():
    if session.get("role") != "admin":
        return redirect("/")

    db      = get_db()
    message = None
    error   = None

    if request.method == "POST":
        name     = request.form["name"]
        roll     = request.form["roll"]
        password = request.form["password"]
        try:
            db.execute(
                "INSERT INTO students (name, roll, password) VALUES (?,?,?)",
                (name, roll, password)
            )
            db.commit()
            message = f"✅ Student {name} added successfully!"
        except:
            error = "❌ Roll number already exists!"

    students = db.execute("SELECT * FROM students ORDER BY roll").fetchall()
    return render_template("admin/add_student.html",
                           students=students,
                           message=message,
                           error=error)

@app.route("/admin/delete_student/<int:student_id>")
def delete_student(student_id):
    if session.get("role") != "admin":
        return redirect("/")
    db = get_db()
    db.execute("DELETE FROM students WHERE id=?", (student_id,))
    db.commit()
    return redirect("/admin/add_student")

@app.route("/admin/add_teacher", methods=["GET", "POST"])
def add_teacher():
    if session.get("role") != "admin":
        return redirect("/")

    db      = get_db()
    message = None
    error   = None

    if request.method == "POST":
        name     = request.form["name"]
        username = request.form["username"]
        password = request.form["password"]
        try:
            db.execute(
                "INSERT INTO teachers (name, username, password) VALUES (?,?,?)",
                (name, username, password)
            )
            db.commit()
            message = f"✅ Teacher {name} added successfully!"
        except:
            error = "❌ Username already exists!"

    teachers = db.execute("SELECT * FROM teachers ORDER BY name").fetchall()
    return render_template("admin/add_teacher.html",
                           teachers=teachers,
                           message=message,
                           error=error)

@app.route("/admin/delete_teacher/<int:teacher_id>")
def delete_teacher(teacher_id):
    if session.get("role") != "admin":
        return redirect("/")
    db = get_db()
    db.execute("DELETE FROM teachers WHERE id=?", (teacher_id,))
    db.commit()
    return redirect("/admin/add_teacher")

@app.route("/admin/view_attendance")
def admin_view_attendance():
    if session.get("role") != "admin":
        return redirect("/")

    db            = get_db()
    students      = db.execute("SELECT * FROM students ORDER BY roll").fetchall()
    selected_roll = request.args.get("roll", "")
    records       = []
    total = absent = percent = 0
    sel_name = ""

    if selected_roll:
        records = db.execute(
            "SELECT date, lecture_no, status, teacher FROM attendance WHERE roll=? ORDER BY date DESC, lecture_no ASC",
            (selected_roll,)
        ).fetchall()
        total   = len(records)
        absent  = sum(1 for r in records if r[2] == "Absent")
        percent = round(((total - absent) / total * 100), 2) if total > 0 else 0
        student = db.execute("SELECT name FROM students WHERE roll=?", (selected_roll,)).fetchone()
        if student:
            sel_name = student[0]

    return render_template("admin/view_attendance.html",
                           students=students,
                           records=records,
                           selected_roll=selected_roll,
                           sel_name=sel_name,
                           total=total,
                           absent=absent,
                           present=total - absent,
                           percent=percent)

@app.route("/admin/edit_attendance", methods=["GET", "POST"])
def admin_edit_attendance():
    if session.get("role") != "admin":
        return redirect("/")

    db            = get_db()
    students      = db.execute("SELECT * FROM students ORDER BY roll").fetchall()
    selected_roll = request.args.get("roll", "")
    records       = []
    sel_name      = ""
    message       = None
    error         = None
    cutoff_date   = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")

    if selected_roll:
        records = db.execute(
            """SELECT a.id, a.date, a.lecture_no, a.status, a.teacher
               FROM attendance a
               WHERE a.roll=? AND a.date >= ?
               ORDER BY a.date DESC, a.lecture_no ASC""",
            (selected_roll, cutoff_date)
        ).fetchall()
        student = db.execute("SELECT name FROM students WHERE roll=?", (selected_roll,)).fetchone()
        if student:
            sel_name = student[0]

    if request.method == "POST":
        att_id     = request.form["att_id"]
        new_status = request.form["new_status"]
        att_date   = request.form["att_date"]

        if att_date < cutoff_date:
            error = "❌ Cannot edit attendance older than 2 days!"
        else:
            db.execute("UPDATE attendance SET status=? WHERE id=?", (new_status, att_id))
            db.commit()
            message = "✅ Attendance updated!"

        selected_roll = request.form.get("roll", "")
        if selected_roll:
            records = db.execute(
                """SELECT a.id, a.date, a.lecture_no, a.status, a.teacher
                   FROM attendance a
                   WHERE a.roll=? AND a.date >= ?
                   ORDER BY a.date DESC, a.lecture_no ASC""",
                (selected_roll, cutoff_date)
            ).fetchall()
            student = db.execute("SELECT name FROM students WHERE roll=?", (selected_roll,)).fetchone()
            if student:
                sel_name = student[0]

    return render_template("admin/edit_attendance.html",
                           students=students,
                           records=records,
                           selected_roll=selected_roll,
                           sel_name=sel_name,
                           message=message,
                           error=error,
                           cutoff_date=cutoff_date)

@app.route("/admin/edit_timetable", methods=["GET", "POST"])
def admin_edit_timetable():
    if session.get("role") != "admin":
        return redirect("/")

    db = get_db()
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    message = None
    error = None

    if request.method == "POST":
        action = request.form["action"]

        if action == "add":
            day = request.form["day"]
            lecture_no = request.form["lecture_no"]
            teacher_name = request.form["teacher_name"]
            subject = request.form["subject"]
            db.execute(
                "INSERT INTO timetable (day, lecture_no, teacher_name, subject) VALUES (?,?,?,?)",
                (day, lecture_no, teacher_name, subject)
            )
            db.commit()
            message = "Timetable entry added successfully!"

        elif action == "update":
            tt_id = request.form["tt_id"]
            teacher_name = request.form["teacher_name"]
            subject = request.form["subject"]
            db.execute(
                "UPDATE timetable SET teacher_name=?, subject=? WHERE id=?",
                (teacher_name, subject, tt_id)
            )
            db.commit()
            message = "Timetable entry updated successfully!"

        elif action == "delete":
            tt_id = request.form["tt_id"]
            db.execute("DELETE FROM timetable WHERE id=?", (tt_id,))
            db.commit()
            message = "Timetable entry deleted successfully!"

    teachers = db.execute("SELECT name FROM teachers ORDER BY name").fetchall()
    timetable = {}
    for day in days:
        timetable[day] = db.execute(
            "SELECT id, lecture_no, subject, teacher_name FROM timetable WHERE day=? ORDER BY lecture_no",
            (day,)
        ).fetchall()

    return render_template("admin/edit_timetable.html",
                           teachers=teachers,
                           timetable=timetable,
                           days=days,
                           message=message,
                           error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)
