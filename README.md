# EduLead - Coaching Admission, Fee Payments and Follow-up CRM

Flask + SQLite web app: admin manages counsellors and courses; counsellors record enquiries, schedule follow-ups (with reminders), confirm admissions, record fee payments and export the fee report.

## Run
```
python -m venv .venv && .venv\Scripts\activate   # Windows (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
python seed.py      # demo data: admin/admin123, counsellor1/counsel123
python run.py       # open http://127.0.0.1:5000
```
## Test and quality
```
pytest --cov=app tests/
pylint app
```

Developed by Divya Vijay Lohar.
Login module added.
Fee report module added.
