Project Title: Study Planner

Name: Mohammad Abdul Haq

Video demo URL: https://www.youtube.com/watch?v=Etj6_e29wLk

Description:

# Study Planner

## Overview

Study Planner is a web application that helps students track how much they study for each subject and understand their study habits over time. After registering and logging in, users can add subjects, log individual study sessions, set weekly targets, and view statistics such as total minutes studied this week, minutes studied today, and their most‑studied subject. The app is built with Flask, SQLite, and Bootstrap and is intended as a final project for CS50x.

---

## Features

- User registration and login with password hashing and session management.
- Add, view, edit, and delete *subjects*.
- Add, view, edit, and delete *study sessions*.
- Track the *type* of each session (e.g., reading, practice, revision).
- Dashboard showing:
  - Minutes studied *today*.
  - Minutes studied in the *last 7 days*.
  - Total number of sessions logged.
  - *Most‑studied subject* for the current week.
- Weekly target (in minutes) per subject with a progress bar showing how much of the goal has been completed.
- Simple, responsive UI using Bootstrap and a dark theme.
- Basic JavaScript enhancements for delete confirmations and auto‑filling the current date in the Add Session form.

---

## Technologies

- *Backend:* Python, Flask
- *Database:* SQLite (via sqlite3)
- *Frontend:* HTML, CSS, Bootstrap 5
- *Templates:* Jinja2
- *Other:* Werkzeug for password hashing, a small custom JavaScript file for UI improvements

---

## Database Design

The application uses a SQLite database study.db with three main tables:

- users
  - id (INTEGER, primary key, autoincrement)
  - username (TEXT, unique, not null)
  - hash (TEXT, not null) – password hash

- subjects
  - id (INTEGER, primary key, autoincrement)
  - user_id (INTEGER, foreign key to users.id)
  - name (TEXT, not null)
  - description (TEXT, optional)
  - weekly_target (INTEGER, default 0) – target minutes per week

- sessions
  - id (INTEGER, primary key, autoincrement)
  - user_id (INTEGER, foreign key to users.id)
  - subject_id (INTEGER, foreign key to subjects.id)
  - date (TEXT, YYYY‑MM‑DD)
  - duration_minutes (INTEGER, not null)
  - type (TEXT, optional: e.g., reading, practice, revision)
  - notes (TEXT, optional)

Each user only sees their own subjects and sessions.

---

## Flask Routes

- GET /
  Landing page. If logged in, redirects to /dashboard. Otherwise shows a short description.

- GET, POST /register
  Register a new user. Validates that username is unique, passwords match, and password length is at least 8 characters. On success, logs the user in and redirects to /dashboard.

- GET, POST /login
  Log in an existing user. Clears any previous session, checks username and password, and stores user_id in the session.

- GET /logout
  Logs the user out by clearing the session and redirects to /.

- GET /dashboard
  Main page after login. Shows summary stats, quick action buttons, the subjects table, and the recent sessions table.
  - Computes:
    - Total minutes studied in the last 7 days.
    - Total minutes studied today.
    - Total number of sessions.
    - Most‑studied subject in the last 7 days.
    - Per‑subject totals and weekly progress.

- GET, POST /subject/add
  Add a new subject. Validates that the name is provided and that the user does not already have a subject with the same name.

- GET, POST /subject/edit/<int:subject_id>
  Edit an existing subject (name, description, weekly target). Ensures the subject belongs to the logged‑in user and prevents duplicate names.

- POST /subject/delete/<int:subject_id>
  Delete a subject and all its sessions for the current user.

- GET, POST /session/add
  Log a new study session. Lets the user select a subject, date, duration, type, and notes.
  Validations:
  - Subject, date, and duration are required.
  - Duration must be a positive integer.
  - Date must be a valid date and not in the future.

- GET, POST /session/edit/<int:session_id>
  Edit an existing session (subject, date, type, duration, notes). Same validations as for adding a session.

- POST /session/delete/<int:session_id>
  Delete a specific session for the current user.

All routes that require a logged‑in user are decorated with @login_required, implemented in helpers.py.

---

## File Structure

- app.py – main Flask application with routes, database queries, and logic.
- helpers.py – login_required decorator and any helper functions.
- init_db.py – script to create/initialize the SQLite database and tables.
- study.db – SQLite database file.
- requirements.txt – Python dependencies.
- templates/
  - layout.html – base template with navbar, Bootstrap, and flash messages.
  - index.html – landing page.
  - register.html – registration form.
  - login.html – login form.
  - dashboard.html – main dashboard with stats, subjects, and recent sessions.
  - add_subject.html – form to add a subject.
  - edit_subject.html – form to edit a subject.
  - add_session.html – form to log a new session.
  - edit_session.html – form to edit an existing session.
- static/
  - styles.css – custom dark theme and layout tweaks.
  - script.js – small JavaScript file for logout pop-up for logging out.

---

## How to Run

1. *Install dependencies* (in your project folder):
2. *Initialize the database*:
3. *Run the Flask app*:
4. Open a browser and visit:
5. Register a new account, login, add subjects, log sessions, and explore the dashboard.
