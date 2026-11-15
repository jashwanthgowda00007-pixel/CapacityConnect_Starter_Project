# Capacity Connect — Learning Management Portal

A Flask + MySQL mini-project for students, teachers and administrators.

## Features in this starter build
- Registration and login with Werkzeug password hashing
- Student, teacher and admin role-based dashboards
- Course creation, browsing and student enrollment
- Learning resource links
- Multiple-choice assessments with automatic marking
- Topic-wise skill analysis and practice recommendations

## 1. Requirements
- Python 3.10+
- MySQL Server 8+
- VS Code (recommended)

## 2. Create the database
Open MySQL Workbench or a MySQL terminal and execute `schema.sql`.

Example terminal command:
```bash
mysql -u root -p < schema.sql
```

## 3. Create and activate a virtual environment
Windows PowerShell:
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```
macOS/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 4. Install dependencies
```bash
pip install -r requirements.txt
```
On Windows, `mysqlclient` may require its matching wheel/build dependencies. If installation fails, install the MySQL development/build prerequisites or use a Python version with a compatible mysqlclient wheel.

## 5. Configure environment variables
Copy `.env.example` to `.env` and set your MySQL username/password and a strong Flask secret key.
Make sure the database name matches `capacity_connect`.

## 6. Run the application
```bash
python app.py
```
Open http://127.0.0.1:5000

## 7. First-use demo flow
1. Register a Teacher account.
2. Sign in as the teacher and create a course.
3. Open the course and add learning resources.
4. Add quiz questions. Use a topic such as `Python loops`.
5. Register a Student account in another browser/incognito window.
6. Browse courses, enroll, open the course and attempt the quiz.
7. Open Skill analysis to see topic-wise performance and recommendations.

## Admin account
For a local demo, create a user through registration and then promote it in MySQL:
```sql
UPDATE users SET role='admin' WHERE email='your-email@example.com';
```
Sign out and sign in again to refresh the session role.

## Important security / project limitations
- This is a local academic starter project, not production-ready software.
- Public teacher registration is enabled for easy demonstration. In a real deployment, teacher accounts should be approved by an administrator.
- The initial assessment implementation stores one attempt per student per question; retakes and multi-question test sessions can be added in the next iteration.
- Materials are currently added as external URLs rather than uploaded files.
- Add CSRF protection, email verification, rate limiting, audit logs, HTTPS, secure cookie settings and stronger admin controls before public deployment.
- Do not use the development Flask server or `debug=True` in production.

## Suggested next improvements
- Multi-question quizzes and retakes
- File upload for PDF / PPT / video resources
- Assignment submission and teacher grading
- Course completion tracking
- Admin user management
- Charts and exportable performance reports
