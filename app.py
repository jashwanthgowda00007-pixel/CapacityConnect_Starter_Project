from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
mysql = MySQL(app)

def query(sql, args=(), one=False):
    cur = mysql.connection.cursor()
    cur.execute(sql, args)
    data = cur.fetchone() if one else cur.fetchall()
    cur.close()
    return data

def execute(sql, args=()):
    cur = mysql.connection.cursor()
    cur.execute(sql, args)
    mysql.connection.commit()
    last_id = cur.lastrowid
    cur.close()
    return last_id

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if session.get("role") not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator

@app.context_processor
def inject_user():
    return {"current_user": session.get("name"), "current_role": session.get("role")}

@app.route("/")
def index():
    courses = query("""SELECT c.*, u.name AS teacher_name,
        (SELECT COUNT(*) FROM enrollments e WHERE e.course_id=c.id) AS learner_count
        FROM courses c JOIN users u ON u.id=c.teacher_id ORDER BY c.created_at DESC LIMIT 6""")
    return render_template("index.html", courses=courses)

@app.route("/register", methods=["GET", "POST"])
def register(): 
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "student")
        if not name or not email or len(password) < 8 or role not in ("student", "teacher"):
            flash("Enter all details. Password must be at least 8 characters.", "danger")
            return render_template("register.html")
        try:
            execute("INSERT INTO users(name,email,password_hash,role) VALUES(%s,%s,%s,%s)",
                    (name, email, generate_password_hash(password), role))
            flash("Account created. You can now sign in.", "success")
            return redirect(url_for("login"))
        except Exception:
            mysql.connection.rollback()
            flash("That email may already be registered. Please try another.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = query("SELECT * FROM users WHERE email=%s", (email,), one=True)
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    role = session["role"]
    uid = session["user_id"]
    if role == "teacher":
        courses = query("""SELECT c.*, (SELECT COUNT(*) FROM enrollments e WHERE e.course_id=c.id) learner_count
                           FROM courses c WHERE teacher_id=%s ORDER BY c.created_at DESC""", (uid,))
        return render_template("teacher_dashboard.html", courses=courses)
    if role == "admin":
        stats = {
            "users": query("SELECT COUNT(*) n FROM users", one=True)["n"],
            "courses": query("SELECT COUNT(*) n FROM courses", one=True)["n"],
            "enrollments": query("SELECT COUNT(*) n FROM enrollments", one=True)["n"]
        }
        return render_template("admin_dashboard.html", stats=stats)
    courses = query("""SELECT c.*, u.name teacher_name, e.enrolled_at FROM enrollments e
                       JOIN courses c ON c.id=e.course_id JOIN users u ON u.id=c.teacher_id
                       WHERE e.student_id=%s ORDER BY e.enrolled_at DESC""", (uid,))
    attempts = query("""SELECT r.is_correct, a.topic FROM results r JOIN assessments a ON a.id=r.assessment_id
                        WHERE r.student_id=%s""", (uid,))
    total = len(attempts)
    score = round(100 * sum(int(x["is_correct"]) for x in attempts) / total) if total else 0
    return render_template("student_dashboard.html", courses=courses, total=total, score=score)

@app.route("/courses")
def courses():
    items = query("""SELECT c.*, u.name teacher_name,
        (SELECT COUNT(*) FROM enrollments e WHERE e.course_id=c.id) learner_count
        FROM courses c JOIN users u ON u.id=c.teacher_id ORDER BY c.created_at DESC""")
    enrolled_ids = []
    if session.get("role") == "student":
        rows = query("SELECT course_id FROM enrollments WHERE student_id=%s", (session["user_id"],))
        enrolled_ids = [r["course_id"] for r in rows]
    return render_template("courses.html", courses=items, enrolled_ids=enrolled_ids)

@app.route("/courses/create", methods=["GET", "POST"])
@role_required("teacher", "admin")
def create_course():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "General").strip()
        if title:
            execute("INSERT INTO courses(title,description,category,teacher_id) VALUES(%s,%s,%s,%s)",
                    (title, description, category, session["user_id"]))
            flash("Course published successfully.", "success")
            return redirect(url_for("dashboard"))
        flash("Course title is required.", "danger")
    return render_template("create_course.html")

@app.route("/courses/<int:course_id>")
def course_detail(course_id):
    course = query("""SELECT c.*,u.name teacher_name FROM courses c JOIN users u ON u.id=c.teacher_id
                      WHERE c.id=%s""", (course_id,), one=True)
    if not course:
        abort(404)
    materials = query("SELECT * FROM materials WHERE course_id=%s ORDER BY created_at DESC", (course_id,))
    tests = query("SELECT id,title,topic FROM assessments WHERE course_id=%s ORDER BY created_at DESC", (course_id,))
    enrolled = False
    if session.get("role") == "student":
        enrolled = bool(query("SELECT id FROM enrollments WHERE student_id=%s AND course_id=%s",
                              (session["user_id"], course_id), one=True))
    return render_template("course_detail.html", course=course, materials=materials, tests=tests, enrolled=enrolled)

@app.route("/courses/<int:course_id>/enroll", methods=["POST"])
@role_required("student")
def enroll(course_id):
    if not query("SELECT id FROM courses WHERE id=%s", (course_id,), one=True):
        abort(404)
    try:
        execute("INSERT INTO enrollments(student_id,course_id) VALUES(%s,%s)", (session["user_id"], course_id))
        flash("You are enrolled in this course.", "success")
    except Exception:
        mysql.connection.rollback()
        flash("You are already enrolled in this course.", "info")
    return redirect(url_for("course_detail", course_id=course_id))

@app.route("/courses/<int:course_id>/materials/add", methods=["POST"])
@role_required("teacher", "admin")
def add_material(course_id):
    course = query("SELECT * FROM courses WHERE id=%s", (course_id,), one=True)
    if not course:
        abort(404)
    if session["role"] == "teacher" and course["teacher_id"] != session["user_id"]:
        abort(403)
    title = request.form.get("title", "").strip()
    resource_url = request.form.get("resource_url", "").strip()
    if title and resource_url.startswith(("https://", "http://")):
        execute("INSERT INTO materials(course_id,title,resource_url) VALUES(%s,%s,%s)",
                (course_id, title, resource_url))
        flash("Learning resource added.", "success")
    else:
        flash("Enter a title and a valid http(s) resource link.", "danger")
    return redirect(url_for("course_detail", course_id=course_id))

@app.route("/courses/<int:course_id>/assessments/add", methods=["POST"])
@role_required("teacher", "admin")
def add_assessment(course_id):
    course = query("SELECT * FROM courses WHERE id=%s", (course_id,), one=True)
    if not course:
        abort(404)
    if session["role"] == "teacher" and course["teacher_id"] != session["user_id"]:
        abort(403)
    fields = ["title", "topic", "question", "option_a", "option_b", "option_c", "option_d", "correct_option"]
    vals = [request.form.get(f, "").strip() for f in fields]
    if all(vals) and vals[-1] in ("a", "b", "c", "d"):
        execute("""INSERT INTO assessments(course_id,title,topic,question,option_a,option_b,option_c,option_d,correct_option)
                   VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)""", (course_id, *vals))
        flash("Assessment question added.", "success")
    else:
        flash("Complete every question field.", "danger")
    return redirect(url_for("course_detail", course_id=course_id))

@app.route("/assessment/<int:assessment_id>", methods=["GET", "POST"])
@role_required("student")
def assessment(assessment_id):
    item = query("""SELECT a.*, c.title course_title FROM assessments a JOIN courses c ON c.id=a.course_id
                    JOIN enrollments e ON e.course_id=c.id AND e.student_id=%s WHERE a.id=%s""",
                 (session["user_id"], assessment_id), one=True)
    if not item:
        abort(404)
    previous = query("SELECT * FROM results WHERE student_id=%s AND assessment_id=%s",
                     (session["user_id"], assessment_id), one=True)
    if request.method == "POST" and not previous:
        choice = request.form.get("answer", "")
        if choice not in ("a", "b", "c", "d"):
            flash("Choose an answer.", "warning")
        else:
            correct = choice == item["correct_option"]
            execute("INSERT INTO results(student_id,assessment_id,selected_option,is_correct) VALUES(%s,%s,%s,%s)",
                    (session["user_id"], assessment_id, choice, correct))
            flash("Correct answer!" if correct else "Not quite. Review the topic and try other practice questions.", "success" if correct else "warning")
            return redirect(url_for("assessment", assessment_id=assessment_id))
    return render_template("assessment.html", item=item, previous=previous)

@app.route("/skill-analysis")
@role_required("student")
def skill_analysis():
    rows = query("""SELECT a.topic, COUNT(*) attempts, SUM(r.is_correct) correct_count
                    FROM results r JOIN assessments a ON a.id=r.assessment_id
                    WHERE r.student_id=%s GROUP BY a.topic ORDER BY a.topic""", (session["user_id"],))
    analysis = []
    for row in rows:
        pct = round(100 * int(row["correct_count"]) / int(row["attempts"]))
        if pct < 50:
            advice = "Needs practice: revisit lessons and attempt beginner exercises."
        elif pct < 75:
            advice = "Developing: revise key concepts and complete more practice."
        else:
            advice = "Strong: try advanced problems and help peers."
        analysis.append({**row, "percentage": pct, "advice": advice})
    return render_template("skill_analysis.html", analysis=analysis)

@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="You do not have permission to view this page."), 403

@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, message="The page or resource was not found."), 404

if __name__ == "__main__":
    app.run(debug=True)
