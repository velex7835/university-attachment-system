import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'attachment.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute('PRAGMA journal_mode=WAL;')
        conn.execute('PRAGMA busy_timeout=5000;')
    except Exception:
        pass
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('student', 'coordinator', 'admin')),
            student_id_num TEXT UNIQUE,
            department TEXT,
            degree_program TEXT,
            phone TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Placements Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS placements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER UNIQUE NOT NULL,
            company_name TEXT NOT NULL,
            company_address TEXT NOT NULL,
            city TEXT NOT NULL,
            latitude REAL DEFAULT -1.286389,
            longitude REAL DEFAULT 36.817223,
            industry_sector TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            supervisor_name TEXT NOT NULL,
            supervisor_email TEXT NOT NULL,
            supervisor_phone TEXT NOT NULL,
            supervisor_title TEXT,
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected')),
            rejection_feedback TEXT,
            letter_ref_no TEXT UNIQUE NOT NULL,
            eval_token TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')

    # Weekly Logbooks Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS logbooks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            placement_id INTEGER NOT NULL,
            week_number INTEGER NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            task_summary TEXT NOT NULL,
            skills_acquired TEXT NOT NULL,
            challenges_faced TEXT,
            hours_logged INTEGER DEFAULT 40,
            status TEXT NOT NULL DEFAULT 'submitted' CHECK(status IN ('draft', 'submitted', 'verified', 'revision_requested')),
            coordinator_feedback TEXT,
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            verified_at TIMESTAMP,
            UNIQUE(placement_id, week_number),
            FOREIGN KEY (placement_id) REFERENCES placements(id) ON DELETE CASCADE
        )
    ''')

    # Industry Supervisor Evaluations Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            placement_id INTEGER UNIQUE NOT NULL,
            punctuality_score INTEGER CHECK(punctuality_score BETWEEN 0 AND 20),
            technical_skills_score INTEGER CHECK(technical_skills_score BETWEEN 0 AND 30),
            teamwork_score INTEGER CHECK(teamwork_score BETWEEN 0 AND 20),
            initiative_score INTEGER CHECK(initiative_score BETWEEN 0 AND 30),
            total_score INTEGER CHECK(total_score BETWEEN 0 AND 100),
            supervisor_comments TEXT,
            recommendation TEXT,
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (placement_id) REFERENCES placements(id) ON DELETE CASCADE
        )
    ''')

    # Final Weighted Grades Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS final_grades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            placement_id INTEGER UNIQUE NOT NULL,
            logbook_score REAL DEFAULT 0.0,      -- Out of 30%
            supervisor_score REAL DEFAULT 0.0,   -- Out of 50%
            defense_score REAL DEFAULT 0.0,      -- Out of 20%
            total_weighted_grade REAL DEFAULT 0.0, -- Out of 100%
            letter_grade TEXT DEFAULT 'Pending',
            graded_by INTEGER,
            graded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (placement_id) REFERENCES placements(id) ON DELETE CASCADE,
            FOREIGN KEY (graded_by) REFERENCES users(id)
        )
    ''')

    # Audit Logs Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            user_name TEXT,
            action TEXT NOT NULL,
            details TEXT,
            ip_address TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()

def add_audit_log(user_id, user_name, action, details, ip_address='127.0.0.1', conn=None):
    should_close = False
    if conn is None:
        conn = get_db_connection()
        should_close = True

    conn.execute(
        'INSERT INTO audit_logs (user_id, user_name, action, details, ip_address) VALUES (?, ?, ?, ?, ?)',
        (user_id, user_name, action, details, ip_address)
    )
    if should_close:
        conn.commit()
        conn.close()

def calculate_final_grade(placement_id, conn=None):
    should_close = False
    if conn is None:
        conn = get_db_connection()
        should_close = True

    # 1. Calculate Logbook Score (30%)
    # Verified logbooks get full credit per week
    verified_logs = conn.execute(
        'SELECT COUNT(*) FROM logbooks WHERE placement_id = ? AND status = "verified"',
        (placement_id,)
    ).fetchone()[0]
    
    total_logs = conn.execute(
        'SELECT COUNT(*) FROM logbooks WHERE placement_id = ?',
        (placement_id,)
    ).fetchone()[0]

    # Assume max 8 weeks standard logbook duration
    max_weeks = max(total_logs, 8)
    logbook_score = round(min(30.0, (verified_logs / max_weeks) * 30.0), 2) if max_weeks > 0 else 0.0

    # 2. Get External Supervisor Evaluation Score (50%)
    eval_row = conn.execute(
        'SELECT total_score FROM evaluations WHERE placement_id = ?', (placement_id,)
    ).fetchone()

    supervisor_score = 0.0
    if eval_row and eval_row['total_score'] is not None:
        # Scale 100-point total score to 50% weight
        supervisor_score = round((eval_row['total_score'] / 100.0) * 50.0, 2)

    # 3. Existing Defense Score (20%)
    grade_row = conn.execute(
        'SELECT defense_score FROM final_grades WHERE placement_id = ?', (placement_id,)
    ).fetchone()
    defense_score = grade_row['defense_score'] if grade_row else 0.0

    total_weighted_grade = round(logbook_score + supervisor_score + defense_score, 2)

    # Determine letter grade
    if total_weighted_grade >= 70.0:
        letter_grade = 'A'
    elif total_weighted_grade >= 60.0:
        letter_grade = 'B'
    elif total_weighted_grade >= 50.0:
        letter_grade = 'C'
    elif total_weighted_grade >= 40.0:
        letter_grade = 'D'
    else:
        letter_grade = 'F'

    # Save or update final grades record
    if grade_row:
        conn.execute('''
            UPDATE final_grades
            SET logbook_score = ?, supervisor_score = ?, total_weighted_grade = ?, letter_grade = ?, graded_at = CURRENT_TIMESTAMP
            WHERE placement_id = ?
        ''', (logbook_score, supervisor_score, total_weighted_grade, letter_grade, placement_id))
    else:
        conn.execute('''
            INSERT INTO final_grades (placement_id, logbook_score, supervisor_score, defense_score, total_weighted_grade, letter_grade)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (placement_id, logbook_score, supervisor_score, defense_score, total_weighted_grade, letter_grade))

    if should_close:
        conn.commit()
        conn.close()

    return {
        'logbook_score': logbook_score,
        'supervisor_score': supervisor_score,
        'defense_score': defense_score,
        'total_weighted_grade': total_weighted_grade,
        'letter_grade': letter_grade
    }
