# Attendance Management System

A simple Flask and SQLite web app for managing students, marking daily attendance,
and viewing attendance reports.

## Features

- Add and delete students
- Mark each student as Present or Absent for a selected date
- Update attendance records for the same date
- View dashboard totals
- Filter attendance reports by class and date range
- Local SQLite database with no separate database server required

## Project Structure

```text
attendance-management-system/
  app.py
  requirements.txt
  templates/
  static/css/
```

## Run Locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Push to GitHub

```bash
git init
git add .
git commit -m "Initial attendance management system"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/attendance-management-system.git
git push -u origin main
```

## Notes

The app creates `attendance.db` automatically on first run. The database file is
ignored by Git so each installation can keep its own local data.
