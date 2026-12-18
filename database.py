import sqlite3

def init_db():

    conn = sqlite3.connect("interview.db")
    cursor = conn.cursor()

    # Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    # Resume Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS resumes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_email TEXT,
        role TEXT,
        resume_file TEXT,
        upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Interviews Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS interviews(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_email TEXT,
        role TEXT,
        current_question INTEGER DEFAULT 0,
        total_score INTEGER DEFAULT 0,
        interview_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Interview Answers Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS interview_answers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        interview_id INTEGER,
        question TEXT,
        answer TEXT,
        score INTEGER,
        feedback TEXT
    )
    """)

    # NEW TABLE
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS interview_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_email TEXT,
        score INTEGER,
        report TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()

init_db()