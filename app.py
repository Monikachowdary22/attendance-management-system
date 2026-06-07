from datetime import date, datetime
from pathlib import Path
import sqlite3

from flask import Flask, flash, redirect, render_template, request, url_for


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "attendance.db"

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-key"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roll_no TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                class_name TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                attendance_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Present', 'Absent')),
                remarks TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                UNIQUE(student_id, attendance_date),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """
        )


@app.before_request
def ensure_database():
    init_db()


@app.route("/")
def dashboard():
    selected_date = request.args.get("date", date.today().isoformat())
    with get_db() as conn:
        stats = conn.execute(
            """
            SELECT
                COUNT(s.id) AS total_students,
                SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_count,
                SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_count
            FROM students s
            LEFT JOIN attendance a
                ON a.student_id = s.id AND a.attendance_date = ?
            """,
            (selected_date,),
        ).fetchone()
        recent = conn.execute(
            """
            SELECT s.roll_no, s.name, s.class_name, a.status, a.attendance_date, a.remarks
            FROM attendance a
            JOIN students s ON s.id = a.student_id
            ORDER BY a.attendance_date DESC, s.roll_no ASC
            LIMIT 8
            """
        ).fetchall()

    return render_template(
        "dashboard.html",
        selected_date=selected_date,
        stats=stats,
        recent=recent,
    )


@app.route("/students", methods=["GET", "POST"])
def students():
    if request.method == "POST":
        roll_no = request.form["roll_no"].strip()
        name = request.form["name"].strip()
        class_name = request.form["class_name"].strip()

        if not roll_no or not name or not class_name:
            flash("All student fields are required.", "error")
            return redirect(url_for("students"))

        try:
            with get_db() as conn:
                conn.execute(
                    """
                    INSERT INTO students (roll_no, name, class_name, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (roll_no, name, class_name, datetime.now().isoformat(timespec="seconds")),
                )
            flash("Student added successfully.", "success")
        except sqlite3.IntegrityError:
            flash("Roll number already exists.", "error")

        return redirect(url_for("students"))

    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM students ORDER BY class_name ASC, roll_no ASC"
        ).fetchall()
    return render_template("students.html", students=rows)


@app.route("/students/<int:student_id>/delete", methods=["POST"])
def delete_student(student_id):
    with get_db() as conn:
        conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
    flash("Student deleted.", "success")
    return redirect(url_for("students"))


@app.route("/attendance", methods=["GET", "POST"])
def attendance():
    selected_date = request.values.get("attendance_date", date.today().isoformat())

    if request.method == "POST":
        with get_db() as conn:
            students_rows = conn.execute("SELECT id FROM students").fetchall()
            for student in students_rows:
                status = request.form.get(f"status_{student['id']}", "Absent")
                remarks = request.form.get(f"remarks_{student['id']}", "").strip()
                conn.execute(
                    """
                    INSERT INTO attendance
                        (student_id, attendance_date, status, remarks, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(student_id, attendance_date)
                    DO UPDATE SET status = excluded.status, remarks = excluded.remarks
                    """,
                    (
                        student["id"],
                        selected_date,
                        status,
                        remarks,
                        datetime.now().isoformat(timespec="seconds"),
                    ),
                )
        flash("Attendance saved.", "success")
        return redirect(url_for("attendance", attendance_date=selected_date))

    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT
                s.id, s.roll_no, s.name, s.class_name,
                COALESCE(a.status, 'Absent') AS status,
                COALESCE(a.remarks, '') AS remarks
            FROM students s
            LEFT JOIN attendance a
                ON a.student_id = s.id AND a.attendance_date = ?
            ORDER BY s.class_name ASC, s.roll_no ASC
            """,
            (selected_date,),
        ).fetchall()

    return render_template(
        "attendance.html",
        students=rows,
        selected_date=selected_date,
    )


@app.route("/report")
def report():
    class_name = request.args.get("class_name", "").strip()
    start_date = request.args.get("start_date", "")
    end_date = request.args.get("end_date", "")

    filters = []
    params = []

    if class_name:
        filters.append("s.class_name = ?")
        params.append(class_name)
    if start_date:
        filters.append("a.attendance_date >= ?")
        params.append(start_date)
    if end_date:
        filters.append("a.attendance_date <= ?")
        params.append(end_date)

    where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

    with get_db() as conn:
        classes = conn.execute(
            "SELECT DISTINCT class_name FROM students ORDER BY class_name"
        ).fetchall()
        rows = conn.execute(
            f"""
            SELECT
                s.roll_no,
                s.name,
                s.class_name,
                COUNT(a.id) AS marked_days,
                SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_days,
                SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_days
            FROM students s
            LEFT JOIN attendance a ON a.student_id = s.id
            {where_clause}
            GROUP BY s.id
            ORDER BY s.class_name ASC, s.roll_no ASC
            """,
            params,
        ).fetchall()

    return render_template(
        "report.html",
        rows=rows,
        classes=classes,
        class_name=class_name,
        start_date=start_date,
        end_date=end_date,
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
