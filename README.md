# 🗺️ University Attachment & Internship Management System

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Python](https://img.shields.io/badge/Python-3.13-brightgreen.svg)
![Flask](https://img.shields.io/badge/Framework-Flask-blue.svg)
![GIS](https://img.shields.io/badge/GIS--Map-Leaflet.js-emerald.svg)

A web-based Industrial Attachment Tracking System bridging the gap between University Coordinators, Deployed Students, and External Industry Supervisors across Kenya.

---

## 🌟 Standout Features

- 📍 **Interactive Leaflet.js GIS Deployment Map**:
  - Live interactive map rendering pinpoint markers of student attachment placements across Kenyan towns (Nairobi, Mombasa, Kisumu, Nakuru, Eldoret) with company & sector details.

- 🔑 **Passwordless External Supervisor Token Evaluation Link**:
  - Industry field supervisors receive a secure cryptographic token URL (`/evaluate/<eval_token>`). Clicking the link opens a passwordless assessment form where they can review the student's weekly logbooks and score performance out of 100 (*Punctuality 20%, Technical Competency 30%, Teamwork 20%, Initiative 30%*).

- 📜 **ReportLab PDF Introduction Letter Generator**:
  - Generates official University Recommendation Letters addressed to company host managers, embedded with unique reference numbers and verification QR Codes (`/verify_letter/<ref_no>`).

- 📅 **Tamper-Proof Digital Weekly Logbooks**:
  - Students log weekly technical tasks, tools used, and acquired competencies with timestamp validation to prevent backdating.

- ⚖️ **Weighted Grading Engine & CSV Export**:
  - Calculates aggregated grades automatically:
    - **Weekly Logbooks**: 30%
    - **Industry Supervisor Assessment**: 50%
    - **Oral Presentation / Defense**: 20%
  - One-click CSV export of the entire class score sheet.

---

## 🚀 Quick Start Guide

### 1. Clone & Navigate
```bash
git clone https://github.com/velex7835/digital-clearance-system.git
cd digital-clearance-system/university_attachment_system
```

### 2. Run the Application
Run the startup script (launches on **port 5001** to avoid conflict with Project 1!):
```bash
./run.sh
```

Or manually:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python seed_data.py
python app.py
```

Access the portal in your browser at: **`http://127.0.0.1:5001`**

---

## 💡 Demo Account Credentials

| Role | Username / Link | Password | Highlights |
| :--- | :--- | :--- | :--- |
| **University Coordinator** | `coordinator1` | `password123` | GIS Map, Logbook Verification & CSV Export |
| **Director of Attachments** | `admin` | `admin123` | Master Admin Dashboard |
| **Fresh Student (Pending)** | `student_demo` | `password123` | Kevin Wambua (Pending Placement Approval) |
| **Active Student** | `student2` | `password123` | Mercy Chebet (KCB Bank Logbook Active) |
| **Cleared Student (89.2% A)** | `student1` | `password123` | Dennis Mwangi (Safaricom PLC) |
| **Passwordless Supervisor Link** | `/evaluate/EVAL-TOKEN-MERCY-8902` | *None (Token)* | Direct Passwordless Evaluation Portal |
