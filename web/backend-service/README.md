# Backend Service

Django REST API of the system. The Game Application and the Web Dashboard both talk to it.

## Components

| Folder | Role |
|---|---|
| `config/` | Django settings, main URLs, and serving of the built dashboard |
| `authentication/` | Login, token refresh, logout, lockout, access control |
| `patients/` | Patient Management: register a patient, assign to a physiotherapist, patient list and details |
| `progress/` | Progress Calculation: weekly adherence, status, low-activity flag |
| `sessionapi/` | Session API: the game uploads a finished session here |
| `data_access/` | Data Access: models of the database (patient, physiotherapist, assignment, session) |

## API

| Endpoint | Used for |
|---|---|
| `/api/auth/login/`, `refresh/`, `logout/`, `check/` | login and tokens |
| `/api/patients/` | patient list and registration |
| `/api/patients/<id>/` | patient details |
| `/api/patients/<id>/sessions/` | session history of one patient |
| `/api/sessions/` | the game uploads a session (POST) and a patient reads their own sessions (GET) |

Every request is checked in the backend: a physiotherapist sees only their own patients, and a patient sees only their own sessions. The built dashboard is served at `/`, and the admin page is at `/admin/`.

## Run

    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt

Copy `.env.example` to `.env` and fill in your own values (never commit `.env`). Then:

    python manage.py migrate
    python manage.py runserver

## Tests

    python manage.py test

The database user needs the `CREATEDB` permission, because the tests create a temporary database.

See the main `README.md` in the repository root for the full steps.