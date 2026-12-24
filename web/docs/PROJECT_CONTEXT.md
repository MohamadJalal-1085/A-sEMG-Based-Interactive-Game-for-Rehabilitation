# EMG Rehab System: Project Context

Read this file first. It explains what the project is, how it is organized, what is already done, and the rules for working on it. It is based on the team's final RAD (Requirements Analysis Document) and final SDD (System Design Document). If something here conflicts with a task prompt, ask before deciding.

## 1. The project in one paragraph

The **EMG Biofeedback Rehabilitation Game System** helps patients who are recovering from partial paralysis to keep up their physiotherapy exercises. The patient puts surface EMG electrodes on a muscle. An ESP32 reads and filters the muscle signal and sends it over Bluetooth to a Unity game on a Windows PC. The strength of the muscle contraction controls the game (parkour or car racing), so the exercise feels like play. When a session ends, the game uploads a summary of the session to a web backend. The physiotherapist logs in to a web dashboard to register patients and follow their progress remotely.

This is a university graduation project (Işık University, COMP/SOFT 4902/4912, team 12).
Team: Ammar (22COMP1048), Kenan (21COMP1073), Mohamad (21SOFT1085).
**Mohamad builds the web part** (Backend Service, Web Dashboard, and the Database). Ammar and Kenan build the hardware and the Unity game.

## 2. Architecture: five subsystems

| Subsystem | What it is | Owner |
|---|---|---|
| Sensing Unit | Electrodes, analog front-end, ESP32 firmware (C++) | Ammar, Kenan |
| Game Application | Unity game (C#) on a Windows PC | Ammar, Kenan |
| Backend Service | Django REST API | Mohamad |
| Web Dashboard | React app for physiotherapists | Mohamad |
| Database | PostgreSQL | Mohamad |

Dependencies: the Game Application uses the Sensing Unit (Bluetooth) and the Backend Service (HTTPS). The Web Dashboard uses the Backend Service (HTTPS). The Backend Service uses the Database (SQL). Style: client-server, with a layered backend.

### Interfaces (the "services" each subsystem offers)

- **SignalStream** (Sensing Unit, over Bluetooth): `scanForDevices()`, `connect(deviceId)`, `transmitMuscleData()`, `reconnect()`
- **AuthAPI** (Backend Service, HTTPS): `login(username, password)`, `logout(token)`, `checkToken(token)`
- **PatientAPI** (Backend Service, HTTPS): `registerPatient(details)`, `getPatientList()`, `getPatientDetails(patientId)`
- **SessionAPI** (Backend Service, HTTPS): `uploadSession(session)`, `getEarlierSessions(patientId)`, `getSessionHistory(patientId, dateRange)`, `getProgress(patientId, dateRange)`
- **SQL interface** (Database): `findUser`, `checkDuplicatePatient`, `createPatient`, `assignPatient`, `findPatients`, `saveSession`, `findSessions`

The game uses SignalStream, AuthAPI, and SessionAPI. The dashboard uses AuthAPI, PatientAPI, and SessionAPI. Only the Backend Service uses the SQL interface.

### Components inside the Backend Service

API Layer (receives requests), Authentication and Access Control, Patient Management, Session Management, Progress Calculation, and Data Access. **Data Access is the only component that talks to the database.**

## 3. Repository layout

GitHub repo: `MohamadJalal-1085/emg-rehab-dashboard` (private). Branches: `main` (stable) and `dev` (current work).
Local path: `C:\Projects\emg-rehab-dashboard`

```
emg-rehab-dashboard/
├── sensing-unit/            (teammates: analog-front-end/, firmware/)
├── game-application/        (teammates: Unity project)
├── backend-service/         Django project (Mohamad)
│   ├── manage.py
│   ├── requirements.txt
│   ├── .env                 secrets, NOT in Git
│   ├── venv/                virtual environment, NOT in Git
│   ├── config/              Django settings, urls, wsgi, asgi
│   ├── api/                 API Layer
│   ├── authentication/      Authentication and Access Control
│   ├── patients/            Patient Management
│   ├── rehab_sessions/      Session Management (not "sessions": Django already has that name)
│   ├── progress/            Progress Calculation
│   └── data_access/         Data Access (models live here)
├── web-dashboard/           React app (Mohamad)
│   └── src/ pages/ services/ auth/ components/
├── database/schema/
└── docs/                    RAD, SDD, diagrams, reports
```

The folder names mirror the SDD architecture on purpose (the professor asked for this). Keep the names.

## 4. Technology and current state (19 November 2026)

- Windows 11, PowerShell. Python 3.14.6. Virtual environment: `backend-service\venv` (activate with `.\venv\Scripts\Activate.ps1`).
- Installed: Django 6.1.3, djangorestframework 3.18.3, djangorestframework-simplejwt 5.5.1, psycopg2-binary 2.9.13, django-cors-headers 4.9.0, django-environ 0.14.0, django-axes 9.0.0.
- PostgreSQL 17 is installed and running. Database `emg_rehab` and restricted user `emg_app` exist. The password is only in `.env`.
- The `.env` file exists in `backend-service/` with these keys: `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`. It is ignored by Git.
- The Django project `config` was created (`django-admin startproject config .`). The development server runs.
- **`config/settings.py` is still the default** (SQLite, hard-coded secret key). It has not been connected to `.env` or PostgreSQL yet.
- The six folders inside `backend-service/` (api, authentication, ...) are plain folders with `.gitkeep`, not Django apps yet.
- The frontend is not created yet (only the folder structure).

## 5. Database schema (from SDD section 3.4)

Four tables. Passwords are never stored as plain text, only as hashes (Django's default PBKDF2).

**Physiotherapist** (table `physiotherapist`)
`physio_id` int PK, `username` text unique, `password` text (hash), `full_name` text, `failed_attempts` int, `locked_until` datetime

**Patient** (table `patient`)
`patient_id` int PK, `username` text, `password` text (hash), `name` text, `age` int, `target_muscle` text, `sessions_per_week` int (planned sessions per week), `notes` text, `failed_attempts` int, `locked_until` datetime

**Assignment** (table `assignment`)
`patient_id` int PK and FK to Patient (so it is unique: every patient belongs to exactly one physiotherapist), `physio_id` int FK to Physiotherapist, `assigned_at` datetime

**Session** (table `session`)
`session_id` int PK, `patient_id` int FK to Patient, `date_time` datetime, `duration_seconds` int, `score` int, `peak_force` float, `status` text (`completed` or `stopped early`), `uploaded_at` datetime

Notes from the SDD:
- The game creates the `session_id` when a session starts. If an upload is repeated after a failure, the backend recognizes the id and must not create a second row.
- Sessions that were stopped early are saved too.
- Weekly adherence and the date of the last session are calculated when a page opens. They are not stored.
- Only the final session values are stored (no raw EMG signal).

## 6. Security rules to follow in the backend (SDD section 3.5)

- Roles: Patient and Physiotherapist. Physiotherapist accounts are created by the dev team in the Django admin, not through the app. Patients are registered by a physiotherapist, and the system generates the username and a random password, shown once.
- Tokens: a short-lived access token (carries user id and role) and a refresh token. The dashboard keeps the access token in memory, and the refresh token in an HttpOnly, Secure, SameSite cookie. Automatic logout after 30 minutes of inactivity.
- Lock an account after 5 failed logins for 15 minutes, rate-limit login by IP, and never say whether the username or the password was wrong.
- Every endpoint checks the role first, then filters by ownership. A record that belongs to someone else returns "not found", not "forbidden".
- The patient id comes from the token, never from the request body.
- The dashboard API rejects patient tokens. The session-upload API rejects physiotherapist tokens.
- No edit or delete endpoints for sessions.
- Production: HTTPS with HSTS, the database reachable only from the backend with its restricted account, and logs of logins, lockouts, registrations, and record access (never passwords or tokens).

## 7. Use cases (from the RAD)

UC-01 Register Patient · UC-02 Log In · UC-03 Connect Sensor Device · UC-04 Select Exercise Environment · UC-05 Play Gamified Rehabilitation Session · UC-06 View Session Summary · UC-07 Monitor Patient Progress Remotely.

The web part covers UC-01, UC-02, and UC-07, plus the upload and history of sessions from UC-05 and UC-06.

Dashboard screens (low-fidelity mockups exist): Login; Patient List (columns Patient, Last session, This week, Status); Add New Patient form (name, age, target muscle, planned sessions per week, notes); Patient Created (username and password shown once, with a Copy button); Patient Overview (adherence card, date range filter, two charts for peak force and score, and a session history table).

## 8. Planned work (Trello)

Setup: repository (done), backend setup, frontend setup, database models and migrations.
Backend: AuthAPI, brute-force protection, PatientAPI, SessionAPI, access control, security settings, Postman tests, creating physiotherapist accounts in the Django admin.
Frontend: Login page and session handler, API client, Patient List, Patient Form, Patient Overview, empty and error states.
Final: sample data, test with the Unity game, deployment, final tests.

## 9. Working rules (for the AI agent)

1. The developer is a student who wants to **learn** from your work. Keep the code simple and add short comments that explain why. Do not use advanced tricks.
2. **Never read, print, copy, or edit the contents of `.env`.** Never put a secret in code, logs, reports, or chat.
3. **Do not run git commands that change anything** (no add, commit, push, pull, checkout, merge). `git status` and `git diff` are fine. The developer commits by hand.
4. Work only inside `web/backend-service/` and `web/docs/`. Do not touch the other subsystem folders.
5. Do not install new packages. Use only what is in `requirements.txt`. If a package is missing, stop and ask.
6. Do not change PostgreSQL users, passwords, or drop databases. Migrations only go forward.
7. Do not build features that are not in the current task (no endpoints, login logic, or serializers unless asked).
8. Follow the names and fields in this file and the SDD exactly. If you must deviate, explain why in your report.
9. If a command fails twice, stop and report instead of trying random fixes.
10. After the work, write the report requested in the task prompt.
