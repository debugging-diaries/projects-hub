
import sqlite3
import os
import re

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    session,
    flash
)

from werkzeug.utils import secure_filename
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from ai.resume_parser import extract_text
from ai.interviewer import generate_questions
from ai.evaluator import evaluate_answer

app = Flask(__name__)

app.secret_key = "secret123"

UPLOAD_FOLDER = "uploads/resumes"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE_PATH = os.path.join(BASE_DIR, "interview.db")

UPLOAD_FOLDER = os.path.join(
    BASE_DIR, "uploads", "resumes"
)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def home():

    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(
            request.form["password"]
        )

        conn = get_db_connection()

        try:

            conn.execute("""
                INSERT INTO users(name, email, password)
                VALUES (?, ?, ?)
            """, (name, email, password))

            conn.commit()

            flash("Registration Successful!")

            return redirect("/login")

        except sqlite3.IntegrityError:

            flash("Email already exists.")

        finally:

            conn.close()

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute("""
            SELECT *
            FROM users
            WHERE email=?
        """, (email,)).fetchone()

        conn.close()

        if user and check_password_hash(
            user["password"], password
        ):

            session["user"] = user["name"]
            session["email"] = user["email"]

            return redirect("/dashboard")

        else:

            flash("Invalid Email or Password.")

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():

    if "user" not in session:

        return redirect("/login")

    conn = get_db_connection()

    total = conn.execute("""
        SELECT COUNT(*) AS total
        FROM interview_history
        WHERE user_email=?
    """, (session["email"],)).fetchone()["total"]

    avg = conn.execute("""
        SELECT AVG(score) AS average
        FROM interview_history
        WHERE user_email=?
    """, (session["email"],)).fetchone()["average"]

    best = conn.execute("""
        SELECT MAX(score) AS best
        FROM interview_history
        WHERE user_email=?
    """, (session["email"],)).fetchone()["best"]

    conn.close()

    return render_template(
        "dashboard.html",
        total=total,
        average=round(avg or 0),
        best=best or 0
    )


@app.route("/upload_resume", methods=["GET", "POST"])
def upload_resume():

    if "user" not in session:

        return redirect("/login")

    if request.method == "POST":

        role = request.form["role"]

        file = request.files.get("resume")

        if not file or file.filename == "":

            flash("Please choose a PDF file.")

            return redirect("/upload_resume")

        if not file.filename.lower().endswith(".pdf"):

            flash("Only PDF files are allowed.")

            return redirect("/upload_resume")

        filename = secure_filename(file.filename)

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            filename
        )

        file.save(filepath)

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO resumes(user_email, role, resume_file)
            VALUES (?, ?, ?)
        """, (
            session["email"],
            role,
            filename
        ))

        conn.commit()

        conn.close()

        flash("Resume uploaded successfully!")

        return redirect("/dashboard")

    return render_template("upload_resume.html")

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")

@app.route("/start_interview")
def start_interview():

    if "user" not in session:

        return redirect("/login")

    conn = get_db_connection()

    try:

        # Get the latest uploaded resume

        resume = conn.execute("""
            SELECT *
            FROM resumes
            WHERE user_email=?
            ORDER BY id DESC
            LIMIT 1
        """, (session["email"],)).fetchone()

        if resume is None:

            flash("Please upload your resume first.")

            return redirect("/upload_resume")

        # Get PDF path

        pdf_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            resume["resume_file"]
        )

        if not os.path.exists(pdf_path):

            raise FileNotFoundError(
                "Uploaded resume file not found."
            )

        # Extract resume text

        resume_text = extract_text(pdf_path)

        if not resume_text or not resume_text.strip():

            raise ValueError(
                "Could not extract text from resume."
            )

        # Generate questions using AI

        questions = generate_questions(
            resume["role"],
            resume_text
        )

        # Convert response into a list

        if isinstance(questions, str):

            question_list = questions.splitlines()

        elif isinstance(questions, list):

            question_list = questions

        else:

            raise ValueError(
                "Invalid questions format returned."
            )

        # Remove numbering

        cleaned_questions = []

        for q in question_list:

            q = str(q).strip()

            if not q:

                continue

            q = re.sub(
                r"^\s*\d+[\.\)]\s*",
                "",
                q
            ).strip()

            if q:

                cleaned_questions.append(q)

        if not cleaned_questions:

            flash("No questions were generated. Please try again.")

            return redirect("/dashboard")

        # Store questions in session

        session["questions"] = cleaned_questions

        session["answers"] = []

        session["current_question"] = 0

        # Create interview record

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO interviews(user_email, role)
            VALUES (?, ?)
        """, (
            session["email"],
            resume["role"]
        ))

        conn.commit()

        session["interview_id"] = cursor.lastrowid

        return redirect("/question")

    except Exception as e:

        print("INTERVIEW ERROR:", str(e))

        flash(
            "Something went wrong while starting your interview. "
            "Please check the terminal."
        )

        return redirect("/dashboard")

    finally:

        conn.close()

@app.route("/question", methods=["GET", "POST"])
def question():

    if "questions" not in session:

        return redirect("/dashboard")

    questions = session["questions"]

    current = session["current_question"]

    if not questions:

        flash("No interview questions found.")

        return redirect("/dashboard")

    # Save submitted answer

    if request.method == "POST":

        answer = request.form.get("answer", "").strip()

        if not answer:

            flash("Please enter your answer.")

            return redirect("/question")

        answers = session["answers"]

        answers.append(answer)

        session["answers"] = answers

        current += 1

        session["current_question"] = current

    # Check interview completion

    if current >= len(questions):

        return redirect("/evaluate")

    progress = int(
        (current / len(questions)) * 100
    )

    return render_template(
        "question.html",
        question=questions[current],
        number=current + 1,
        total=len(questions),
        progress=progress
    )

@app.route("/evaluate")
def evaluate():

    if "user" not in session:

        return redirect("/login")

    questions = session.get("questions", [])

    answers = session.get("answers", [])

    interview_id = session.get("interview_id")

    if not questions or not interview_id:

        flash("No interview found.")

        return redirect("/dashboard")

    conn = get_db_connection()

    total_score = 0

    try:

        for q, a in zip(questions, answers):

            # Default evaluation

            score = 0

            feedback = "Answer recorded successfully."

            # AI evaluation

            try:

                result = evaluate_answer(q, a)

                if isinstance(result, dict):

                    score = int(result.get("score", 0))

                    feedback = str(
                        result.get("feedback", feedback)
                    )

                elif isinstance(result, tuple):

                    score = int(result[0])

                    feedback = str(result[1])

            except Exception as e:

                print("EVALUATION ERROR:", str(e))

            # Keep score within 0-10

            score = max(0, min(10, score))

            print(f"ANSWER: {a!r} -> SCORE: {score}")

            total_score += score

            conn.execute("""
                INSERT INTO interview_answers(
                    interview_id,
                    question,
                    answer,
                    score,
                    feedback
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                interview_id,
                q,
                a,
                score,
                feedback
            ))

        # Calculate percentage

        overall = round(
            total_score / (len(questions) * 10) * 100
        )

        # Update interview table

        conn.execute("""
            UPDATE interviews
            SET total_score=?
            WHERE id=?
        """, (
            total_score,
            interview_id
        ))

        # Save history

        conn.execute("""
            INSERT INTO interview_history(
                user_email,
                score,
                report
            )
            VALUES (?, ?, ?)
        """, (
            session["email"],
            overall,
            "Interview Completed Successfully"
        ))

        conn.commit()

        return render_template(
            "result.html",
            overall=overall
        )

    except Exception as e:

        conn.rollback()

        print("EVALUATION ERROR:", str(e))

        flash("Could not evaluate the interview.")

        return redirect("/dashboard")

    finally:

        conn.close()

        session.pop("questions", None)
        session.pop("answers", None)
        session.pop("current_question", None)
        session.pop("interview_id", None)



@app.route("/history")
def history():

    if "user" not in session:

        return redirect("/login")

    conn = get_db_connection()

    interviews = conn.execute("""
        SELECT *
        FROM interview_history
        WHERE user_email=?
        ORDER BY created_at DESC
    """, (session["email"],)).fetchall()

    conn.close()

    return render_template(
        "history.html",
        interviews=interviews
    )


if __name__ == "__main__":

    app.run(debug=True)
