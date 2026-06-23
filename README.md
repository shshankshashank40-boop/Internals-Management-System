# Internals-Management-System
# Internals Management System (mini)

Short description
A small web app to manage student internals, marks, and reports for colleges/departments.

## Features
- Create and manage students, subjects, and internal marks
- Role-based access (admin/teacher)
- CSV import/export of marks
- Simple web UI and REST API

## Tech stack
- Python 3.11
- (Django / Flask / FastAPI) — replace with your framework
- SQLite (default) — replace with Postgres for production

## Quick start (macOS)
```bash
cd /path/to/project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# adjust below to your framework
python manage.py migrate
python manage.py runserver 8000
# or for Flask/FastAPI:
# export FLASK_APP=app.py; flask run
