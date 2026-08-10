import os
import sqlite3
import uuid
from werkzeug.security import generate_password_hash
from database import get_db_connection, init_db, calculate_final_grade

def seed_database():
    init_db()
    conn = get_db_connection()
    cursor = conn.cursor()

    # Clear existing tables for clean seed
    cursor.execute('DELETE FROM audit_logs')
    cursor.execute('DELETE FROM final_grades')
    cursor.execute('DELETE FROM evaluations')
    cursor.execute('DELETE FROM logbooks')
    cursor.execute('DELETE FROM placements')
    cursor.execute('DELETE FROM users')

    # 1. Insert Admin & Coordinators
    cursor.execute(
        '''INSERT INTO users (username, password_hash, full_name, email, role, department)
           VALUES (?, ?, ?, ?, 'admin', 'Directorate of Industrial Attachments')''',
        ('admin', generate_password_hash('admin123'), 'Dr. Kennedy O. Ochieng', 'attachments@university.ac.ke')
    )
    admin_id = cursor.lastrowid

    coordinators_data = [
        ('coordinator1', 'password123', 'Dr. Beatrice Wanjiku', 'b.wanjiku@university.ac.ke', 'School of Computing & IT'),
        ('coordinator2', 'password123', 'Eng. Victor Kiprop', 'v.kiprop@university.ac.ke', 'Department of Electrical & Telecoms'),
    ]

    coord_ids = {}
    for uname, pwd, name, email, dept in coordinators_data:
        cursor.execute(
            '''INSERT INTO users (username, password_hash, full_name, email, role, department)
               VALUES (?, ?, ?, ?, 'coordinator', ?)''',
            (uname, generate_password_hash(pwd), name, email, dept)
        )
        coord_ids[uname] = cursor.lastrowid

    # 2. Insert Students & Placements
    students_placements = [
        # Student 1: Fully Cleared & Graded
        {
            'uname': 'student1', 'pwd': 'password123', 'name': 'Dennis Mwangi', 'email': 'd.mwangi@student.ac.ke',
            'reg_no': 'BIT/1092/2023', 'dept': 'School of Computing & IT', 'prog': 'B.Sc. Information Technology',
            'company': 'Safaricom PLC HQ', 'address': 'Safaricom House, Waiyaki Way', 'city': 'Nairobi',
            'lat': -1.2612, 'lon': 36.7871, 'sector': 'Telecommunications & Cloud Solutions',
            'start': '2026-05-04', 'end': '2026-08-01',
            'sup_name': 'Eng. Daniel Kiptoo', 'sup_email': 'd.kiptoo@safaricom.co.ke', 'sup_phone': '+254722000111', 'sup_title': 'Senior DevOps Lead',
            'status': 'approved', 'ref_no': 'REF-2026-ATTACH-8901', 'token': 'EVAL-TOKEN-DENNIS-8901',
            'eval_scores': {'punctuality': 19, 'tech': 28, 'teamwork': 19, 'initiative': 28, 'total': 94, 'comments': 'Exceptional student engineer! Demonstrated outstanding grasp of CI/CD pipelines and microservices.'},
            'defense_score': 18.5
        },
        # Student 2: Deployed - Ready for External Supervisor Evaluation Demo
        {
            'uname': 'student2', 'pwd': 'password123', 'name': 'Mercy Chebet', 'email': 'm.chebet@student.ac.ke',
            'reg_no': 'CS/4491/2023', 'dept': 'School of Computing & IT', 'prog': 'B.Sc. Computer Science',
            'company': 'KCB Bank Group HQ', 'address': 'KCB Towers, Upper Hill', 'city': 'Nairobi',
            'lat': -1.2985, 'lon': 36.8188, 'sector': 'Fintech & Banking Systems',
            'start': '2026-05-11', 'end': '2026-08-15',
            'sup_name': 'Agnes Mutua', 'sup_email': 'a.mutua@kcbgroup.com', 'sup_phone': '+254711099222', 'sup_title': 'Head of Cyber Security',
            'status': 'approved', 'ref_no': 'REF-2026-ATTACH-8902', 'token': 'EVAL-TOKEN-MERCY-8902',
            'eval_scores': None,
            'defense_score': 0.0
        },
        # Student 3: Mombasa Placement
        {
            'uname': 'student3', 'pwd': 'password123', 'name': 'Brian Omondi', 'email': 'b.omondi@student.ac.ke',
            'reg_no': 'ENG/0192/2023', 'dept': 'Department of Electrical & Telecoms', 'prog': 'B.Sc. Telecommunications Engineering',
            'company': 'Kenya Airways Engineering Base', 'address': 'Moi International Airport Base', 'city': 'Mombasa',
            'lat': -4.043477, 'lon': 39.668206, 'sector': 'Aviation Avionics & Network Systems',
            'start': '2026-05-18', 'end': '2026-08-22',
            'sup_name': 'Capt. James Otieno', 'sup_email': 'j.otieno@kenya-airways.com', 'sup_phone': '+254733445566', 'sup_title': 'Avionics Network Manager',
            'status': 'approved', 'ref_no': 'REF-2026-ATTACH-8903', 'token': 'EVAL-TOKEN-BRIAN-8903',
            'eval_scores': {'punctuality': 18, 'tech': 25, 'teamwork': 18, 'initiative': 25, 'total': 86, 'comments': 'Highly diligent student with great technical discipline in RF engineering.'},
            'defense_score': 16.0
        },
        # Student 4: Kisumu Regional Placement
        {
            'uname': 'student4', 'pwd': 'password123', 'name': 'Faith Kiprono', 'email': 'f.kiprono@student.ac.ke',
            'reg_no': 'SE/8821/2023', 'dept': 'School of Computing & IT', 'prog': 'B.Sc. Software Engineering',
            'company': 'ICT Authority Kenya (Kisumu Hub)', 'address': 'Prospero House, Oginga Odinga Street', 'city': 'Kisumu',
            'lat': -0.091702, 'lon': 34.767956, 'sector': 'Public Sector E-Government Infrastructure',
            'start': '2026-05-04', 'end': '2026-08-01',
            'sup_name': 'David Omwamba', 'sup_email': 'd.omwamba@ict.go.ke', 'sup_phone': '+254720998877', 'sup_title': 'Regional ICT Coordinator',
            'status': 'approved', 'ref_no': 'REF-2026-ATTACH-8904', 'token': 'EVAL-TOKEN-FAITH-8904',
            'eval_scores': None,
            'defense_score': 0.0
        },
        # Student Demo: Fresh Placement Pending Approval (Nakuru/Naivasha)
        {
            'uname': 'student_demo', 'pwd': 'password123', 'name': 'Kevin Wambua', 'email': 'k.wambua@student.ac.ke',
            'reg_no': 'CS/0001/2026', 'dept': 'School of Computing & IT', 'prog': 'B.Sc. Computer Science',
            'company': 'KenGen Olkaria Geothermal Plant', 'address': 'Olkaria Power Station, Naivasha', 'city': 'Nakuru',
            'lat': -0.8863, 'lon': 36.3125, 'sector': 'Energy Systems & SCADA Automation',
            'start': '2026-06-01', 'end': '2026-08-31',
            'sup_name': 'Eng. Peter Koech', 'sup_email': 'p.koech@kengen.co.ke', 'sup_phone': '+254712345678', 'sup_title': 'SCADA Automation Engineer',
            'status': 'pending', 'ref_no': 'REF-2026-ATTACH-8905', 'token': 'EVAL-TOKEN-KEVIN-8905',
            'eval_scores': None,
            'defense_score': 0.0
        }
    ]

    for item in students_placements:
        # Create student user
        cursor.execute(
            '''INSERT INTO users (username, password_hash, full_name, email, role, student_id_num, department, degree_program)
               VALUES (?, ?, ?, ?, 'student', ?, ?, ?)''',
            (item['uname'], generate_password_hash(item['pwd']), item['name'], item['email'], item['reg_no'], item['dept'], item['prog'])
        )
        s_id = cursor.lastrowid

        # Insert Placement
        cursor.execute(
            '''INSERT INTO placements (student_id, company_name, company_address, city, latitude, longitude, industry_sector, start_date, end_date, supervisor_name, supervisor_email, supervisor_phone, supervisor_title, status, letter_ref_no, eval_token)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (s_id, item['company'], item['address'], item['city'], item['lat'], item['lon'], item['sector'], item['start'], item['end'], item['sup_name'], item['sup_email'], item['sup_phone'], item['sup_title'], item['status'], item['ref_no'], item['token'])
        )
        p_id = cursor.lastrowid

        # Insert Logbooks for approved placements
        if item['status'] == 'approved':
            logbook_entries = [
                (1, '2026-05-04', '2026-05-08', 'Company orientation, IT infrastructure audit, setup of developer environment & git repository workflow.', 'Git version control, Linux server basic configuration, internal security protocols.', 'Configuring VPN access through corporate firewall.', 40, 'verified', 'Excellent first week submission! Logbook approved.'),
                (2, '2026-05-11', '2026-05-15', 'Assisted network team with router VLAN tagging and monitoring bandwidth usage across regional subnets.', 'VLAN configuration, Wireshark packet capture, CISCO CLI commands.', 'Resolving IP address conflicts on guest WiFi.', 40, 'verified', 'Great technical log.'),
                (3, '2026-05-18', '2026-05-22', 'Developed automated Python script to parse daily system error logs and send alert summaries to Slack channel.', 'Python automation, REST APIs, JSON data parsing, cron job scheduling.', 'Parsing unstructured legacy log formats.', 40, 'verified', 'Outstanding scripting task.'),
                (4, '2026-05-25', '2026-05-29', 'Participated in database maintenance sprint, optimizing PostgreSQL indexing and backup scripts.', 'PostgreSQL indexing, query optimization, pg_dump automated backup.', 'Understanding composite database indices.', 40, 'submitted', None),
            ]
            for w_num, s_dt, e_dt, t_sum, s_acq, c_fac, hrs, l_stat, fb in logbook_entries:
                cursor.execute(
                    '''INSERT INTO logbooks (placement_id, week_number, start_date, end_date, task_summary, skills_acquired, challenges_faced, hours_logged, status, coordinator_feedback, verified_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)''',
                    (p_id, w_num, s_dt, e_dt, t_sum, s_acq, c_fac, hrs, l_stat, fb)
                )

        # Insert Supervisor Evaluation if present
        if item['eval_scores']:
            es = item['eval_scores']
            cursor.execute(
                '''INSERT INTO evaluations (placement_id, punctuality_score, technical_skills_score, teamwork_score, initiative_score, total_score, supervisor_comments, recommendation)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'Highly Recommended for Employment')''',
                (p_id, es['punctuality'], es['tech'], es['teamwork'], es['initiative'], es['total'], es['comments'])
            )

        # Insert Final Grade Record & calculate weighted score
        cursor.execute(
            'INSERT INTO final_grades (placement_id, defense_score, graded_by) VALUES (?, ?, ?)',
            (p_id, item['defense_score'], coord_ids['coordinator1'])
        )

        calculate_final_grade(p_id, conn=conn)

    # 3. Add Audit Logs
    audit_events = [
        (admin_id, 'Dr. Kennedy O. Ochieng', 'SYSTEM_INIT', 'Industrial Attachment System initialized for 2026 Academic Year.'),
        (coord_ids['coordinator1'], 'Dr. Beatrice Wanjiku', 'PLACEMENT_APPROVED', 'Approved placement for Dennis Mwangi (BIT/1092/2023) at Safaricom PLC HQ.'),
        (coord_ids['coordinator1'], 'Dr. Beatrice Wanjiku', 'PLACEMENT_APPROVED', 'Approved placement for Mercy Chebet (CS/4491/2023) at KCB Bank Group HQ.'),
        (coord_ids['coordinator1'], 'Dr. Beatrice Wanjiku', 'LOGBOOK_VERIFIED', 'Verified Week 1 - Week 3 logbooks for Dennis Mwangi.'),
    ]
    for uid, uname, act, det in audit_events:
        cursor.execute(
            'INSERT INTO audit_logs (user_id, user_name, action, details) VALUES (?, ?, ?, ?)',
            (uid, uname, act, det)
        )

    conn.commit()
    conn.close()
    print("Attachment system database successfully seeded with Kenyan university placement data!")

if __name__ == '__main__':
    seed_database()
