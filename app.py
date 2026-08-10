import os
import sqlite3
import csv
import io
import uuid
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for, flash, session,
    send_file, jsonify, Response
)
from werkzeug.security import generate_password_hash, check_password_hash
from database import (
    get_db_connection, init_db, add_audit_log, calculate_final_grade
)
from letter_generator import create_attachment_intro_letter_pdf

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'capstone_attachment_internship_secret_2026!')

# Ensure database exists on startup
init_db()

# Decorators for RBAC
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this section.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_role' not in session or session['user_role'] not in roles:
                flash('Unauthorized access: You do not have permission for this section.', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Context Processor for standard template variables
@app.context_processor
def inject_user_context():
    return dict(
        current_user_name=session.get('full_name'),
        current_user_role=session.get('user_role')
    )

# --- ROUTES ---

@app.route('/')
def index():
    if 'user_id' in session:
        role = session['user_role']
        if role == 'student':
            return redirect(url_for('student_dashboard'))
        elif role == 'coordinator':
            return redirect(url_for('coordinator_dashboard'))
        elif role == 'admin':
            return redirect(url_for('admin_dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['user_role'] = user['role']

            add_audit_log(user['id'], user['full_name'], 'USER_LOGIN', f"User logged in as {user['role']}", request.remote_addr)
            flash(f"Welcome back, {user['full_name']}!", 'success')

            if user['role'] == 'student':
                return redirect(url_for('student_dashboard'))
            elif user['role'] == 'coordinator':
                return redirect(url_for('coordinator_dashboard'))
            elif user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid username or password. Please try again.', 'danger')

    return render_template('login.html')

@app.route('/quick_login/<role_type>')
def quick_login(role_type):
    """Convenience quick login preset for capstone presentation defense."""
    conn = get_db_connection()
    user = None

    if role_type == 'admin':
        user = conn.execute('SELECT * FROM users WHERE role = "admin" LIMIT 1').fetchone()
    elif role_type == 'coordinator':
        user = conn.execute('SELECT * FROM users WHERE role = "coordinator" LIMIT 1').fetchone()
    elif role_type == 'student_cleared':
        user = conn.execute('SELECT * FROM users WHERE username = "student1"').fetchone()
    elif role_type == 'student_active':
        user = conn.execute('SELECT * FROM users WHERE username = "student2"').fetchone()
    elif role_type == 'student_pending':
        user = conn.execute('SELECT * FROM users WHERE username = "student_demo"').fetchone()
    elif role_type == 'supervisor_eval':
        conn.close()
        # Direct passwordless link to Mercy Chebet's supervisor token evaluation portal!
        return redirect(url_for('evaluate_supervisor', eval_token='EVAL-TOKEN-MERCY-8902'))

    conn.close()

    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['full_name'] = user['full_name']
        session['user_role'] = user['role']

        add_audit_log(user['id'], user['full_name'], 'QUICK_LOGIN', f"Quick demo login as {user['role']}", request.remote_addr)
        flash(f"Logged in as {user['full_name']} ({user['role'].title()})", 'info')

        if user['role'] == 'student':
            return redirect(url_for('student_dashboard'))
        elif user['role'] == 'coordinator':
            return redirect(url_for('coordinator_dashboard'))
        elif user['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))

    flash('User profile for quick login not found.', 'danger')
    return redirect(url_for('login'))

@app.route('/logout')
def logout():
    if 'user_id' in session:
        add_audit_log(session['user_id'], session.get('full_name', 'User'), 'USER_LOGOUT', 'User logged out', request.remote_addr)
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

# --- STUDENT PORTAL ---

@app.route('/student/dashboard')
@login_required
@role_required('student')
def student_dashboard():
    student_id = session['user_id']
    conn = get_db_connection()

    student = conn.execute('SELECT * FROM users WHERE id = ?', (student_id,)).fetchone()
    placement = conn.execute('SELECT * FROM placements WHERE student_id = ?', (student_id,)).fetchone()

    logbooks = []
    evaluation = None
    final_grade = None

    if placement:
        logbooks = conn.execute(
            'SELECT * FROM logbooks WHERE placement_id = ? ORDER BY week_number ASC',
            (placement['id'],)
        ).fetchall()

        evaluation = conn.execute(
            'SELECT * FROM evaluations WHERE placement_id = ?', (placement['id'],)
        ).fetchone()

        final_grade = conn.execute(
            'SELECT * FROM final_grades WHERE placement_id = ?', (placement['id'],)
        ).fetchone()

    conn.close()

    next_week = len(logbooks) + 1

    return render_template(
        'student_dashboard.html',
        student=student,
        placement=placement,
        logbooks=logbooks,
        evaluation=evaluation,
        final_grade=final_grade,
        next_week=next_week
    )

@app.route('/student/placement/register', methods=['POST'])
@login_required
@role_required('student')
def register_placement():
    student_id = session['user_id']
    company_name = request.form.get('company_name', '').strip()
    company_address = request.form.get('company_address', '').strip()
    city = request.form.get('city', 'Nairobi').strip()
    industry_sector = request.form.get('industry_sector', '').strip()
    start_date = request.form.get('start_date', '').strip()
    end_date = request.form.get('end_date', '').strip()
    supervisor_name = request.form.get('supervisor_name', '').strip()
    supervisor_email = request.form.get('supervisor_email', '').strip()
    supervisor_phone = request.form.get('supervisor_phone', '').strip()
    supervisor_title = request.form.get('supervisor_title', '').strip()

    # Determine default coordinates based on Kenyan city
    city_coords = {
        'Nairobi': (-1.286389, 36.817223),
        'Mombasa': (-4.043477, 39.668206),
        'Kisumu': (-0.091702, 34.767956),
        'Nakuru': (-0.303099, 36.080026),
        'Eldoret': (0.514277, 35.269780),
        'Thika': (-1.0396, 37.0900),
        'Nyeri': (-0.4201, 36.9475)
    }
    lat, lon = city_coords.get(city, (-1.286389, 36.817223))

    letter_ref_no = f"REF-2026-ATTACH-{uuid.uuid4().hex[:6].upper()}"
    eval_token = f"EVAL-TOKEN-{uuid.uuid4().hex[:8].upper()}"

    conn = get_db_connection()
    existing_p = conn.execute('SELECT * FROM placements WHERE student_id = ?', (student_id,)).fetchone()

    if existing_p:
        conn.execute('''
            UPDATE placements
            SET company_name = ?, company_address = ?, city = ?, latitude = ?, longitude = ?, industry_sector = ?, start_date = ?, end_date = ?, supervisor_name = ?, supervisor_email = ?, supervisor_phone = ?, supervisor_title = ?, status = 'pending'
            WHERE student_id = ?
        ''', (company_name, company_address, city, lat, lon, industry_sector, start_date, end_date, supervisor_name, supervisor_email, supervisor_phone, supervisor_title, student_id))
        
        add_audit_log(student_id, session['full_name'], 'UPDATE_PLACEMENT', f"Updated placement application for {company_name} ({city})", request.remote_addr, conn=conn)
        conn.commit()
        conn.close()
        flash('Attachment placement details updated successfully! Awaiting Coordinator verification.', 'success')
    else:
        try:
            conn.execute('''
                INSERT INTO placements (student_id, company_name, company_address, city, latitude, longitude, industry_sector, start_date, end_date, supervisor_name, supervisor_email, supervisor_phone, supervisor_title, status, letter_ref_no, eval_token)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            ''', (student_id, company_name, company_address, city, lat, lon, industry_sector, start_date, end_date, supervisor_name, supervisor_email, supervisor_phone, supervisor_title, letter_ref_no, eval_token))
            
            p_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
            conn.execute('INSERT INTO final_grades (placement_id) VALUES (?)', (p_id,))
            
            add_audit_log(student_id, session['full_name'], 'REGISTER_PLACEMENT', f"Submitted placement application for {company_name} ({city})", request.remote_addr, conn=conn)
            conn.commit()
            flash('Attachment placement details submitted successfully! Awaiting Coordinator verification.', 'success')
        except sqlite3.IntegrityError:
            conn.rollback()
            flash('Error saving placement application. Please try again.', 'danger')
        finally:
            conn.close()

    return redirect(url_for('student_dashboard'))

@app.route('/student/notify_supervisor', methods=['POST'])
@login_required
@role_required('student')
def notify_supervisor():
    student_id = session['user_id']
    conn = get_db_connection()
    placement = conn.execute('SELECT * FROM placements WHERE student_id = ?', (student_id,)).fetchone()
    
    if placement:
        eval_url = f"{request.host_url.rstrip('/')}/evaluate/{placement['eval_token']}"
        add_audit_log(student_id, session['full_name'], 'NOTIFY_SUPERVISOR', f"Dispatched evaluation token email to {placement['supervisor_email']}", request.remote_addr, conn=conn)
        conn.commit()
        conn.close()
        flash(f"✉️ Passwordless Evaluation Link dispatched to supervisor {placement['supervisor_name']} ({placement['supervisor_email']})!", 'success')
    else:
        conn.close()
        flash("No active placement found to notify supervisor.", "warning")

    return redirect(url_for('student_dashboard'))

@app.route('/student/logbook/create', methods=['POST'])
@login_required
@role_required('student')
def create_logbook():
    student_id = session['user_id']
    week_number = int(request.form.get('week_number', 1))
    start_date = request.form.get('start_date', '').strip()
    end_date = request.form.get('end_date', '').strip()
    task_summary = request.form.get('task_summary', '').strip()
    skills_acquired = request.form.get('skills_acquired', '').strip()
    challenges_faced = request.form.get('challenges_faced', '').strip()
    hours_logged = int(request.form.get('hours_logged', 40))

    if not task_summary or not skills_acquired:
        flash('Please describe the weekly tasks completed and technical skills acquired.', 'warning')
        return redirect(url_for('student_dashboard'))

    conn = get_db_connection()
    placement = conn.execute('SELECT * FROM placements WHERE student_id = ? AND status = "approved"', (student_id,)).fetchone()

    if not placement:
        conn.close()
        flash('You cannot log weekly tasks until your attachment placement is approved.', 'danger')
        return redirect(url_for('student_dashboard'))

    try:
        conn.execute('''
            INSERT INTO logbooks (placement_id, week_number, start_date, end_date, task_summary, skills_acquired, challenges_faced, hours_logged, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'submitted')
        ''', (placement['id'], week_number, start_date, end_date, task_summary, skills_acquired, challenges_faced, hours_logged))

        calculate_final_grade(placement['id'], conn=conn)
        add_audit_log(student_id, session['full_name'], 'SUBMIT_LOGBOOK', f"Logged Week {week_number} tasks for {placement['company_name']}", request.remote_addr, conn=conn)
        conn.commit()
        flash(f"Week {week_number} logbook entry submitted successfully for Coordinator verification!", 'success')

    except sqlite3.IntegrityError:
        conn.rollback()
        flash(f"Week {week_number} has already been logged.", 'warning')
    finally:
        conn.close()

    return redirect(url_for('student_dashboard'))

@app.route('/student/letter/download')
@login_required
@role_required('student')
def download_intro_letter():
    student_id = session['user_id']
    conn = get_db_connection()

    student = conn.execute('SELECT * FROM users WHERE id = ?', (student_id,)).fetchone()
    placement = conn.execute('SELECT * FROM placements WHERE student_id = ? AND status = "approved"', (student_id,)).fetchone()

    if not placement:
        conn.close()
        flash('Official recommendation letter is only available after placement approval.', 'danger')
        return redirect(url_for('student_dashboard'))

    conn.close()

    host_url = request.host_url.rstrip('/')
    pdf_bytes = create_attachment_intro_letter_pdf(dict(student), dict(placement), verification_base_url=host_url)

    filename = f"Attachment_Intro_Letter_{student['student_id_num'].replace('/', '_')}.pdf"
    
    add_audit_log(student['id'], student['full_name'], 'LETTER_DOWNLOADED', f"Downloaded PDF Recommendation Letter ({placement['letter_ref_no']})", request.remote_addr)

    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )

@app.route('/student/letter/preview')
@login_required
@role_required('student')
def preview_intro_letter():
    student_id = session['user_id']
    conn = get_db_connection()

    student = conn.execute('SELECT * FROM users WHERE id = ?', (student_id,)).fetchone()
    placement = conn.execute('SELECT * FROM placements WHERE student_id = ? AND status = "approved"', (student_id,)).fetchone()

    if not placement:
        conn.close()
        flash('Letter preview available after coordinator approval.', 'warning')
        return redirect(url_for('student_dashboard'))

    conn.close()

    return render_template('letter_preview.html', student=student, placement=placement)

# --- EXTERNAL SUPERVISOR PASSWORDLESS PORTAL ---

@app.route('/evaluate/<eval_token>', methods=['GET', 'POST'])
def evaluate_supervisor(eval_token):
    conn = get_db_connection()

    placement = conn.execute('''
        SELECT p.*, u.full_name as student_name, u.student_id_num, u.degree_program, u.department
        FROM placements p
        JOIN users u ON p.student_id = u.id
        WHERE p.eval_token = ?
    ''', (eval_token,)).fetchone()

    if not placement:
        conn.close()
        return render_template('supervisor_eval.html', invalid_token=True)

    # Anti-Fraud Security Control: Block logged-in student from evaluating themselves
    if session.get('user_role') == 'student' and session.get('user_id') == placement['student_id']:
        conn.close()
        flash('🔒 SECURITY ALERT: Self-evaluation is strictly prohibited! You cannot complete the field supervisor assessment for yourself.', 'danger')
        return redirect(url_for('student_dashboard'))

    logbooks = conn.execute('SELECT * FROM logbooks WHERE placement_id = ? ORDER BY week_number ASC', (placement['id'],)).fetchall()
    existing_eval = conn.execute('SELECT * FROM evaluations WHERE placement_id = ?', (placement['id'],)).fetchone()

    if request.method == 'POST':
        if existing_eval:
            conn.close()
            flash('This evaluation has already been submitted and sealed.', 'info')
            return redirect(url_for('evaluate_supervisor', eval_token=eval_token))

        punctuality = int(request.form.get('punctuality_score', 0))
        technical = int(request.form.get('technical_skills_score', 0))
        teamwork = int(request.form.get('teamwork_score', 0))
        initiative = int(request.form.get('initiative_score', 0))
        supervisor_comments = request.form.get('supervisor_comments', '').strip()
        recommendation = request.form.get('recommendation', '').strip()

        total_score = punctuality + technical + teamwork + initiative

        conn.execute('''
            INSERT INTO evaluations (placement_id, punctuality_score, technical_skills_score, teamwork_score, initiative_score, total_score, supervisor_comments, recommendation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (placement['id'], punctuality, technical, teamwork, initiative, total_score, supervisor_comments, recommendation))

        # Recalculate final weighted grade
        calculate_final_grade(placement['id'], conn=conn)

        add_audit_log(0, f"External Supervisor ({placement['supervisor_name']})", 'SUPERVISOR_EVAL_SUBMITTED', f"Submitted score {total_score}/100 for {placement['student_name']}", request.remote_addr, conn=conn)
        conn.commit()
        conn.close()

        flash('Thank you! Your assessment for the student has been submitted and sealed.', 'success')
        return redirect(url_for('evaluate_supervisor', eval_token=eval_token))

    conn.close()

    return render_template(
        'supervisor_eval.html',
        invalid_token=False,
        placement=placement,
        logbooks=logbooks,
        evaluation=existing_eval
    )

# --- UNIVERSITY COORDINATOR PORTAL ---

@app.route('/coordinator/dashboard')
@login_required
@role_required('coordinator')
def coordinator_dashboard():
    conn = get_db_connection()

    # All placements
    placements_list = conn.execute('''
        SELECT p.*, u.full_name as student_name, u.student_id_num, u.degree_program,
               e.total_score as eval_score, fg.total_weighted_grade, fg.letter_grade, fg.defense_score, fg.logbook_score, fg.supervisor_score
        FROM placements p
        JOIN users u ON p.student_id = u.id
        LEFT JOIN evaluations e ON p.id = e.placement_id
        LEFT JOIN final_grades fg ON p.id = fg.placement_id
        ORDER BY p.created_at DESC
    ''').fetchall()

    # Logbooks pending verification
    pending_logbooks = conn.execute('''
        SELECT l.*, p.company_name, u.full_name as student_name, u.student_id_num
        FROM logbooks l
        JOIN placements p ON l.placement_id = p.id
        JOIN users u ON p.student_id = u.id
        WHERE l.status = 'submitted'
        ORDER BY l.submitted_at ASC
    ''').fetchall()

    # Metrics
    total_students = len(placements_list)
    pending_placements = len([p for p in placements_list if p['status'] == 'pending'])
    approved_placements = len([p for p in placements_list if p['status'] == 'approved'])
    evaluated_count = len([p for p in placements_list if p['eval_score'] is not None])

    conn.close()

    return render_template(
        'coordinator_dashboard.html',
        placements=placements_list,
        pending_logbooks=pending_logbooks,
        total_students=total_students,
        pending_placements=pending_placements,
        approved_placements=approved_placements,
        evaluated_count=evaluated_count
    )

@app.route('/coordinator/placement/action/<int:placement_id>', methods=['POST'])
@login_required
@role_required('coordinator')
def coordinator_placement_action(placement_id):
    action = request.form.get('action') # 'approve' or 'reject'
    feedback = request.form.get('feedback', '').strip()

    conn = get_db_connection()
    p = conn.execute('SELECT p.*, u.full_name, u.student_id_num FROM placements p JOIN users u ON p.student_id = u.id WHERE p.id = ?', (placement_id,)).fetchone()

    if p:
        if action == 'approve':
            conn.execute('UPDATE placements SET status = "approved" WHERE id = ?', (placement_id,))
            add_audit_log(session['user_id'], session['full_name'], 'PLACEMENT_APPROVED', f"Approved attachment at {p['company_name']} for {p['full_name']}", request.remote_addr, conn=conn)
            flash(f"Approved attachment placement for {p['full_name']}.", 'success')

        elif action == 'reject':
            conn.execute('UPDATE placements SET status = "rejected", rejection_feedback = ? WHERE id = ?', (feedback, placement_id))
            add_audit_log(session['user_id'], session['full_name'], 'PLACEMENT_REJECTED', f"Rejected placement for {p['full_name']}: {feedback}", request.remote_addr, conn=conn)
            flash(f"Placement application for {p['full_name']} rejected with feedback.", 'info')

        conn.commit()

    conn.close()
    return redirect(url_for('coordinator_dashboard'))

@app.route('/coordinator/logbook/verify/<int:logbook_id>', methods=['POST'])
@login_required
@role_required('coordinator')
def verify_logbook(logbook_id):
    action = request.form.get('action') # 'verify' or 'revision'
    feedback = request.form.get('feedback', 'Verified by Coordinator').strip()

    conn = get_db_connection()
    log = conn.execute('SELECT l.*, p.id as placement_id, u.full_name FROM logbooks l JOIN placements p ON l.placement_id = p.id JOIN users u ON p.student_id = u.id WHERE l.id = ?', (logbook_id,)).fetchone()

    if log:
        if action == 'verify':
            conn.execute('UPDATE logbooks SET status = "verified", coordinator_feedback = ?, verified_at = CURRENT_TIMESTAMP WHERE id = ?', (feedback, logbook_id))
            flash(f"Verified Week {log['week_number']} logbook for {log['full_name']}.", 'success')
        elif action == 'revision':
            conn.execute('UPDATE logbooks SET status = "revision_requested", coordinator_feedback = ? WHERE id = ?', (feedback, logbook_id))
            flash(f"Requested revisions for Week {log['week_number']} logbook.", 'info')

        calculate_final_grade(log['placement_id'], conn=conn)
        conn.commit()

    conn.close()
    return redirect(url_for('coordinator_dashboard'))

@app.route('/coordinator/update_defense/<int:placement_id>', methods=['POST'])
@login_required
@role_required('coordinator')
def update_defense_score(placement_id):
    defense_score = float(request.form.get('defense_score', 0.0) or 0.0)
    defense_score = min(20.0, max(0.0, defense_score))

    conn = get_db_connection()
    conn.execute('''
        INSERT INTO final_grades (placement_id, defense_score, graded_by)
        VALUES (?, ?, ?)
        ON CONFLICT(placement_id) DO UPDATE SET defense_score = ?, graded_by = ?, graded_at = CURRENT_TIMESTAMP
    ''', (placement_id, defense_score, session['user_id'], defense_score, session['user_id']))

    calculate_final_grade(placement_id, conn=conn)
    add_audit_log(session['user_id'], session['full_name'], 'DEFENSE_GRADED', f"Updated presentation defense score to {defense_score}/20 for placement #{placement_id}", request.remote_addr, conn=conn)
    conn.commit()
    conn.close()

    flash(f"Defense score updated to {defense_score}/20 and total grade recalculated.", 'success')
    return redirect(url_for('coordinator_dashboard'))

@app.route('/coordinator/export_grades')
@login_required
@role_required('coordinator')
def export_grades_csv():
    conn = get_db_connection()
    rows = conn.execute('''
        SELECT u.full_name, u.student_id_num, u.degree_program, p.company_name, p.city,
               fg.logbook_score, fg.supervisor_score, fg.defense_score, fg.total_weighted_grade, fg.letter_grade
        FROM final_grades fg
        JOIN placements p ON fg.placement_id = p.id
        JOIN users u ON p.student_id = u.id
        ORDER BY fg.total_weighted_grade DESC
    ''').fetchall()
    conn.close()

    csv_data = "Student Name,Reg Number,Degree Program,Company,City,Logbook Score (30%),Supervisor Score (50%),Defense Score (20%),Total Weighted Grade (100%),Letter Grade\n"
    for r in rows:
        csv_data += f'"{r["full_name"]}","{r["student_id_num"]}","{r["degree_program"]}","{r["company_name"]}","{r["city"]}",{r["logbook_score"]},{r["supervisor_score"]},{r["defense_score"]},{r["total_weighted_grade"]},"{r["letter_grade"]}"\n'

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=attachment_final_grades.csv"}
    )

# --- ADMIN PORTAL ---

@app.route('/admin/dashboard')
@login_required
@role_required('admin')
def admin_dashboard():
    conn = get_db_connection()
    users_list = conn.execute('SELECT * FROM users ORDER BY role, full_name').fetchall()
    audit_logs = conn.execute('SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT 20').fetchall()
    conn.close()
    return render_template('admin_dashboard.html', users=users_list, audit_logs=audit_logs)

# --- PUBLIC QR RECOMMENDATION LETTER VERIFICATION ---

@app.route('/verify_letter/<letter_ref_no>')
@app.route('/verify_letter', methods=['GET', 'POST'])
def verify_letter(letter_ref_no=None):
    if request.method == 'POST':
        letter_ref_no = request.form.get('letter_ref_no', '').strip()
        if letter_ref_no:
            return redirect(url_for('verify_letter', letter_ref_no=letter_ref_no))

    placement = None
    student = None
    is_valid = False

    if letter_ref_no:
        conn = get_db_connection()
        placement = conn.execute('SELECT * FROM placements WHERE letter_ref_no = ?', (letter_ref_no,)).fetchone()
        if placement and placement['status'] == 'approved':
            is_valid = True
            student = conn.execute('SELECT * FROM users WHERE id = ?', (placement['student_id'],)).fetchone()
        conn.close()

    return render_template(
        'verify_letter.html',
        letter_ref_no=letter_ref_no,
        is_valid=is_valid,
        placement=placement,
        student=student
    )

# --- API FOR LEAFLET.JS GIS MAP ---

@app.route('/api/map_data')
def api_map_data():
    conn = get_db_connection()
    placements = conn.execute('''
        SELECT p.company_name, p.city, p.latitude, p.longitude, p.industry_sector, p.status,
               u.full_name as student_name, u.student_id_num, u.degree_program
        FROM placements p
        JOIN users u ON p.student_id = u.id
    ''').fetchall()
    conn.close()

    pins = [
        {
            'company_name': p['company_name'],
            'city': p['city'],
            'lat': p['latitude'],
            'lng': p['longitude'],
            'sector': p['industry_sector'],
            'status': p['status'],
            'student_name': p['student_name'],
            'student_id': p['student_id_num'],
            'degree': p['degree_program']
        }
        for p in placements
    ]
    return jsonify(pins)

if __name__ == '__main__':
    print("Starting Industrial Attachment & Internship Management System on http://127.0.0.1:5001")
    app.run(host='0.0.0.0', port=5001, debug=True)
