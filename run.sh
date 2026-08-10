#!/bin/bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

echo "=== Starting University Attachment & Internship Management System ==="

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    venv/bin/pip install -r requirements.txt
fi

if [ ! -f "attachment.db" ]; then
    echo "Initializing and seeding database..."
    venv/bin/python seed_data.py
fi

echo "Launching application server on http://127.0.0.1:5001..."
venv/bin/python app.py
