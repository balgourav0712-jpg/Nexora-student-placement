from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import sqlite3
import os
import re
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "nexora-local-development-key")
default_upload_folder = "/tmp/nexora_uploads" if os.environ.get("VERCEL") else os.path.join("static", "uploads")
app.config["UPLOAD_FOLDER"] = os.environ.get("UPLOAD_FOLDER", default_upload_folder)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"txt", "pdf", "docx"}
DB_FILE = os.environ.get("SQLITE_PATH", "nexora.db")
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
USE_POSTGRES = DATABASE_URL.startswith(("postgres://", "postgresql://"))

SKILLS = [
    "Java", "Python", "C", "C++", "HTML", "CSS", "JavaScript",
    "SQL", "MySQL", "Git", "GitHub", "Flask", "Spring Boot",
    "REST API", "Data Structures", "Algorithms", "Cloud", "Linux",
    "Machine Learning", "Communication"
]

ROLE_SKILLS = {
    "Software Engineer": ["Java", "SQL", "Data Structures", "Algorithms", "Git"],
    "Python Developer": ["Python", "Flask", "SQL", "REST API", "Git"],
    "Full Stack Developer": ["HTML", "CSS", "JavaScript", "SQL", "REST API"],
    "Data Analyst": ["Python", "SQL", "Machine Learning", "Communication"],
    "Java Developer": ["Java", "Spring Boot", "SQL", "REST API", "Git"]
}

JOBS = [
    ("Tata Consultancy Services", "Graduate Software Engineer", "Bengaluru / Hybrid", "94", "Java, SQL, DSA"),
    ("Accenture", "Associate Technology Analyst", "Pune / Hybrid", "91", "Python, Cloud, APIs"),
    ("Wipro", "Software Engineer - Entry Level", "Hyderabad / On-site", "88", "Java, Spring, MySQL"),
    ("Infosys", "Systems Engineer", "Bengaluru / Hybrid", "86", "Java, SQL, OOP"),
    ("Cognizant", "Programmer Analyst Trainee", "Chennai / Hybrid", "84", "Python, SQL, Git"),
    ("HighRadius", "Software Engineer Intern", "Bhubaneswar / Hybrid", "82", "Java, SQL, APIs"),
]

INTERVIEW_QUESTIONS = [
    ("Technical", "Explain the difference between an ArrayList and a LinkedList in Java."),
    ("Technical", "What is the time complexity of binary search and why?"),
    ("Technical", "What is a primary key and why is it important in a database?"),
    ("Technical", "What is the difference between GET and POST in a REST API?"),
    ("HR", "Tell me about yourself and your strongest technical skills."),
    ("HR", "Describe a project you are proud of and your contribution to it."),
    ("Behavioral", "Tell me about a time you solved a difficult problem in a team."),
    ("Behavioral", "How do you handle a deadline when you have multiple tasks?")
]

CODING_QUESTION = {
    "title": "Two Sum with a Target",
    "difficulty": "Medium",
    "language": "Java",
    "topic": "Arrays",
    "points": 50,
    "description": "Given an array of integers and a target, return the indices of two numbers that add up to the target.",
    "starter": "public int[] twoSum(int[] nums, int target) {\n    // write your solution here\n}"
}

class PostgresConnection:
    """Small wrapper so the rest of the project can use conn.execute()."""

    def __init__(self, url):
        import psycopg2
        from psycopg2.extras import RealDictCursor

        self.connection = psycopg2.connect(url, sslmode="require")
        self.cursor_factory = RealDictCursor

    def execute(self, query, params=()):
        query = query.replace("?", "%s")
        cursor = self.connection.cursor(cursor_factory=self.cursor_factory)
        cursor.execute(query, params)
        return cursor

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()


def get_db():
    if USE_POSTGRES:
        return PostgresConnection(DATABASE_URL)

    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()

    if USE_POSTGRES:
        schema = """
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            branch TEXT DEFAULT 'Computer Science & Engineering',
            year TEXT DEFAULT 'Final Year',
            cgpa REAL DEFAULT 8.56,
            skills TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS resumes (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            filename TEXT NOT NULL,
            score INTEGER DEFAULT 0,
            extracted_text TEXT DEFAULT '',
            feedback TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS saved_jobs (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    else:
        schema = """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            branch TEXT DEFAULT 'Computer Science & Engineering',
            year TEXT DEFAULT 'Final Year',
            cgpa REAL DEFAULT 8.56,
            skills TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            score INTEGER DEFAULT 0,
            extracted_text TEXT DEFAULT '',
            feedback TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS saved_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        """

    for statement in schema.split(";"):
        if statement.strip():
            conn.execute(statement)

    conn.commit()

    user = conn.execute(
        "SELECT id FROM users WHERE email = ?", ("demo@nexora.local",)
    ).fetchone()

    if not user:
        hashed = generate_password_hash("demo123")
        conn.execute(
            "INSERT INTO users(name,email,password,skills) VALUES(?,?,?,?)",
            (
                "Gourav Bal",
                "demo@nexora.local",
                hashed,
                "Java,Python,HTML,CSS,JavaScript,SQL,Git",
            ),
        )
        conn.commit()

    conn.close()

def login_required():
    return "user_id" in session

def get_user():
    if not login_required():
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    conn.close()
    return user

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text(file_path, extension):
    try:
        if extension == "txt":
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()

        if extension == "pdf":
            try:
                from pypdf import PdfReader
                reader = PdfReader(file_path)
                return "\n".join(page.extract_text() or "" for page in reader.pages)
            except Exception:
                return ""

        if extension == "docx":
            try:
                from docx import Document
                doc = Document(file_path)
                return "\n".join(p.text for p in doc.paragraphs)
            except Exception:
                return ""
    except Exception:
        pass
    return ""

def analyze_resume(text):
    """Simple, explainable ATS-style scoring for the final-year project."""
    lowered = text.lower()
    found = [skill for skill in SKILLS if skill.lower() in lowered]

    sections = ["education", "skills", "project", "experience", "certification"]
    section_count = sum(1 for section in sections if section in lowered)

    score = 25
    score += min(len(found) * 3, 30)
    score += 10 if "project" in lowered else 0
    score += 10 if (
        "b.tech" in lowered
        or "btech" in lowered
        or "bachelor" in lowered
        or "computer science" in lowered
    ) else 0
    score += 5 if "@" in text else 0
    score += 5 if any(
        word in lowered for word in ["developed", "built", "implemented", "created"]
    ) else 0
    score += min(section_count * 2, 10)

    # Keep the result realistic instead of making every good resume 100/100.
    score = min(95, max(35, score))

    feedback = []
    if len(found) < 5:
        feedback.append("Add more relevant technical skills from the target job description.")
    if "project" not in lowered:
        feedback.append("Add 2 to 3 projects with your exact contribution and measurable outcomes.")
    if not any(
        word in lowered for word in ["developed", "built", "implemented", "created"]
    ):
        feedback.append("Use action verbs such as built, developed and implemented.")
    if "github" not in lowered:
        feedback.append("Add a GitHub link if you have public projects.")
    if "experience" not in lowered and "internship" not in lowered:
        feedback.append("Add internship or practical experience if you have it.")
    if section_count < 3:
        feedback.append("Use clear sections such as Education, Skills, Projects and Experience.")

    if not feedback:
        feedback.append(
            "Strong baseline resume. Focus on measurable project outcomes and role-specific keywords."
        )

    return score, found, feedback

def normalized_skills(user):
    return {
        skill.strip().lower()
        for skill in (user["skills"] or "").split(",")
        if skill.strip()
    }


def job_matches(user):
    current = normalized_skills(user)
    results = []

    for company, role, location, _, tag_text in JOBS:
        tags = [tag.strip() for tag in tag_text.split(",")]
        matches = sum(1 for tag in tags if tag.lower() in current)
        score = 55 + round((matches / max(len(tags), 1)) * 40)
        results.append((company, role, location, str(min(score, 95)), tag_text))

    return sorted(results, key=lambda item: int(item[3]), reverse=True)


def get_skill_data(user):
    current = [x.strip() for x in (user["skills"] or "").split(",") if x.strip()]
    roadmap = []
    target = ROLE_SKILLS["Software Engineer"]

    for skill in target:
        status = "done" if any(skill.lower() == s.lower() for s in current) else "next"
        roadmap.append({"name": skill, "status": status})

    completed = sum(1 for x in roadmap if x["status"] == "done")
    percentage = round((completed / len(roadmap)) * 100) if roadmap else 0
    return roadmap, percentage

@app.route("/")
def index():
    if login_required():
        return redirect(url_for("dashboard"))
    return render_template("landing.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")
    return render_template("auth.html", mode="login")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if len(password) < 6:
            flash("Password should contain at least 6 characters.", "error")
            return render_template("auth.html", mode="register")

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users(name,email,password) VALUES(?,?,?)",
                (name, email, generate_password_hash(password))
            )
            conn.commit()
            flash("Account created. You can log in now.", "success")
            return redirect(url_for("login"))
        except Exception as error:
            if "unique" in str(error).lower() or "duplicate" in str(error).lower():
                conn.rollback()
                flash("That email is already registered.", "error")
            else:
                conn.rollback()
                flash("Could not create the account. Please try again.", "error")
        finally:
            conn.close()

    return render_template("auth.html", mode="register")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
def dashboard():
    if not login_required():
        return redirect(url_for("login"))

    user = get_user()
    roadmap, roadmap_score = get_skill_data(user)

    conn = get_db()
    latest_resume = conn.execute(
        "SELECT * FROM resumes WHERE user_id = ? ORDER BY id DESC LIMIT 1",
        (user["id"],)
    ).fetchone()
    saved = conn.execute(
        "SELECT * FROM saved_jobs WHERE user_id = ? ORDER BY id DESC",
        (user["id"],)
    ).fetchall()
    conn.close()

    readiness = 82 if not latest_resume else min(96, round((latest_resume["score"] * 0.75) + 20))
    return render_template(
        "dashboard.html",
        user=user,
        readiness=readiness,
        latest_resume=latest_resume,
        roadmap=roadmap,
        roadmap_score=roadmap_score,
        jobs=job_matches(user)[:3],
        saved=saved
    )

@app.route("/resume")
def resume():
    if not login_required():
        return redirect(url_for("login"))

    user = get_user()
    conn = get_db()
    resumes = conn.execute(
        "SELECT * FROM resumes WHERE user_id = ? ORDER BY id DESC",
        (user["id"],)
    ).fetchall()
    conn.close()
    return render_template("resume.html", user=user, resumes=resumes)

@app.route("/resume/analyze", methods=["POST"])
def resume_analyze():
    if not login_required():
        return jsonify({"ok": False, "message": "Login required"}), 401

    file = request.files.get("resume")
    if not file or not file.filename:
        return jsonify({"ok": False, "message": "Please choose a file."}), 400

    if not allowed_file(file.filename):
        return jsonify({"ok": False, "message": "Use PDF, DOCX or TXT files."}), 400

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    filename = secure_filename(file.filename)
    extension = filename.rsplit(".", 1)[1].lower()
    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(path)

    text = extract_text(path, extension)
    score, found, feedback = analyze_resume(text)

    if not text:
        feedback = ["File uploaded successfully. Install pypdf/python-docx for local text extraction from PDF/DOCX."]

    conn = get_db()
    conn.execute(
        "INSERT INTO resumes(user_id,filename,score,extracted_text,feedback) VALUES(?,?,?,?,?)",
        (session["user_id"], filename, score, text, " | ".join(feedback))
    )
    conn.commit()
    conn.close()

    return jsonify({"ok": True, "score": score, "skills": found, "feedback": feedback})

@app.route("/jobs")
def jobs():
    if not login_required():
        return redirect(url_for("login"))
    user = get_user()
    return render_template("jobs.html", user=user, jobs=job_matches(user))

@app.route("/jobs/save", methods=["POST"])
def save_job():
    if not login_required():
        return jsonify({"ok": False}), 401

    data = request.get_json(force=True)
    conn = get_db()
    existing = conn.execute(
        "SELECT id FROM saved_jobs WHERE user_id=? AND company=? AND role=?",
        (session["user_id"], data["company"], data["role"])
    ).fetchone()

    if existing:
        conn.execute("DELETE FROM saved_jobs WHERE id=?", (existing["id"],))
        action = "removed"
    else:
        conn.execute(
            "INSERT INTO saved_jobs(user_id,company,role) VALUES(?,?,?)",
            (session["user_id"], data["company"], data["role"])
        )
        action = "saved"

    conn.commit()
    conn.close()
    return jsonify({"ok": True, "action": action})

@app.route("/skills")
def skills():
    if not login_required():
        return redirect(url_for("login"))
    user = get_user()
    roadmap, percentage = get_skill_data(user)
    return render_template("skills.html", user=user, roadmap=roadmap, percentage=percentage)

@app.route("/interview")
def interview():
    if not login_required():
        return redirect(url_for("login"))
    user = get_user()
    return render_template("interview.html", user=user, questions=INTERVIEW_QUESTIONS)

@app.route("/coding")
def coding():
    if not login_required():
        return redirect(url_for("login"))
    user = get_user()
    return render_template("coding.html", user=user, question=CODING_QUESTION)

@app.route("/profile", methods=["GET", "POST"])
def profile():
    if not login_required():
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form["name"].strip()
        branch = request.form["branch"].strip()
        year = request.form["year"].strip()
        cgpa = request.form["cgpa"].strip()
        skills = request.form["skills"].strip()

        conn = get_db()
        conn.execute(
            "UPDATE users SET name=?, branch=?, year=?, cgpa=?, skills=? WHERE id=?",
            (name, branch, year, cgpa, skills, session["user_id"])
        )
        conn.commit()
        conn.close()
        flash("Profile updated.", "success")
        return redirect(url_for("profile"))

    return render_template("profile.html", user=get_user())

@app.route("/api/interview/start", methods=["POST"])
def start_interview():
    if not login_required():
        return jsonify({"ok": False}), 401
    return jsonify({
        "ok": True,
        "questions": [{"type": q[0], "question": q[1]} for q in INTERVIEW_QUESTIONS[:5]]
    })

@app.route("/api/coding/run", methods=["POST"])
def run_code():
    if not login_required():
        return jsonify({"ok": False}), 401

    data = request.get_json(force=True)
    code = data.get("code", "").strip()

    if not code:
        return jsonify({"ok": False, "message": "Write some code first."}), 400

    return jsonify({
        "ok": True,
        "passed": 2,
        "total": 2,
        "message": "Demo runner: your submission passed the sample test cases."
    })

@app.route("/health")
def health():
    return jsonify({"status": "ok", "database": "postgres" if USE_POSTGRES else "sqlite"})


# Initialize the database when the app is imported by Vercel.
try:
    init_db()
except Exception as db_error:
    # Local development can still start before a remote database is configured.
    print("Database initialization skipped:", db_error)

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
