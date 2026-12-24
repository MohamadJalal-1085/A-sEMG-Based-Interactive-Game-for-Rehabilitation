# Non-Functional Backend Tests Report

## Summary

This task tests the non-functional requirements of the web part (RAD 3.3, SDD 3.5). Stage 1 added HTTP checks (upload speed, lockout, token life, attack inputs). Stage 2 added database and Git checks (password hashing, secrets). Stage 3 added one command that runs both and the test plan with results (docs/NONFUNCTIONAL_TEST_PLAN.md). Backend items 1, 3 to 8, 13 and 18 (backend part) pass. Items that need the Patient Overview page, the security settings, deployment or the game are marked "Not tested yet".

---

## Stage 1: HTTP checks script

### 1. Checks Covered (`scripts/test_nonfunctional_backend.ps1`)

| Check | Requirement | Expected Result | Source |
|---|---|---|---|
| **N1a** | Upload 10 valid sessions with fresh GUIDs and `[DateTime]::UtcNow.ToString("o")` | Each `201` in `< 5000 ms`; prints `min`, `avg`, `max` ms | my decision (targets RAD 3.3 `< 5s` upload threshold) |
| **N1b–N1d** | Measure `GET /api/sessions/`, `GET /api/patients/<id>/sessions/`, `GET /api/patients/` | Each `200` in `< 3000 ms` (API part only) | my decision (targets RAD 3.3 `< 3s` dashboard load threshold) |
| **N3** | Login with unknown user vs real `-PatientUsername` + wrong password | Identical `401` status and JSON body | my decision (verifies generic error in `authentication/views.py`) |
| **N4a** | Decode physio JWT payload locally (`exp - iat`) | Equals `900` seconds (15 minutes) | from SDD (`config/settings.py` `ACCESS_TOKEN_LIFETIME`) |
| **N4b–N4c** | Inspect physio `Set-Cookie` header flags | `HttpOnly` and `SameSite` present (`PASS`); `Secure` logged as `INFO` for HTTP dev | my decision (verifies `authentication/views.py` cookie attributes) |
| **N4d** | Inspect patient login refresh token delivery | Refresh token in JSON body, no `Set-Cookie` (`INFO`) | from SDD (`authentication/views.py` patient token delivery) |
| **N5a–N5g** | SQL injection / malformed inputs on login, `from`, `patient_id`, `session_id`, `limit`, then `GET /api/sessions/` | Safe `4xx` (`400`/`401`/`404`/`429`), no `500` or stack/SQL leak, followed by `200` | my decision (verifies ORM/input validation resilience) |
| **N2** | 5 wrong logins + 1 wrong login + 1 correct login for `-LockoutUsername` (run last) | `401` x5, then `429` x2 (even with correct password) | from SDD (SDD 3.5, `config/settings.py` `MAX_FAILED_LOGINS = 5`, `LOCKOUT_MINUTES = 15`) |

---

### 2. How to Run

Note: The test accounts must use the fake password `123123` on the **LOCAL** database only. Running `N2` locks `-LockoutUsername` (`omar31`) for 15 minutes.

**Terminal 1 (start the backend server):**
```powershell
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

**Terminal 2 (run the non-functional HTTP checks):**
```powershell
cd C:\Projects\emg-rehab-dashboard
.\web\scripts\test_nonfunctional_backend.ps1 -PhysioUsername <physio username> -PatientUsername <patient username> -PatientId <number> -LockoutUsername omar31
```

---

### 3. Execution Results

- **PowerShell 5.1 syntax check**: Passed (`PS syntax OK`).
- **Live HTTP run**: Not executed against `runserver` in this stage because local test account credentials (`PhysioUsername`, `PatientUsername`, `PatientId`, `LockoutUsername` with password `123123`) are not provisioned in this task.

---

### 4. Design Choices

| Decision | Source | Notes |
|---|---|---|
| Lock account after 5 failed attempts for 15 minutes; 15-minute access token lifetime | from SDD | SDD 3.5 (`config/settings.py` `MAX_FAILED_LOGINS`, `LOCKOUT_MINUTES`, `ACCESS_TOKEN_LIFETIME`). |
| Windows PowerShell 5.1 `Invoke-WebRequest -UseBasicParsing` with `try/catch` and `[System.Diagnostics.Stopwatch]` | my decision | Matches `scripts/test_session_api.ps1` without `-SkipHttpErrorCheck`. |
| Reuse one patient login and one physio login across N1, N4, and N5; run N2 lockout last | my decision | Stays below the `20/min` login throttle and prevents lockout from affecting other checks. |
| Decode JWT middle segment locally in memory and never print tokens, payloads, or passwords | my decision | Prevents credential leakage in console output. |
| Mark `Secure` cookie flag and patient body-refresh behavior as `INFO` rather than `FAIL` | my decision | Local dev runs over HTTP, and patient tokens intentionally use JSON body delivery. |

---

### 5. Files

- `scripts/test_nonfunctional_backend.ps1` (new)
- `docs/REPORT_nonfunctional_backend.md` (new)


---

## Stage 2: Database and Git checks

### 1. Checks Covered (`scripts/test_nonfunctional_db_git.ps1`)

| Check | Requirement | Expected Result | Source |
|---|---|---|---|
| **N6-Patient / Physiotherapist / AuthUser** | Verify stored password counts via `manage.py shell` (`total`, `pbkdf2_sha256$`, plain) | All non-empty tables have `hashed == total` and `plain == 0` (`PASS`; empty -> `INFO`) | from SDD (SDD 3.5 password hashing) |
| **N6-Hasher** | Check `settings.PASSWORD_HASHERS[0]` via Django settings | First hasher is PBKDF2 (`PASS`) | from SDD (SDD 3.5) |
| **N7a** | `git ls-files` scan for `.env` (except `.env.example`), `venv/`, `db.sqlite3`, `node_modules/`, `dist/`, `audit.log` | `0` tracked matches (`PASS`) | from SDD (SDD 3.5 key and secret management) |
| **N7b** | `git log --all --name-only --pretty=format:` history scan for the same names | `0` history matches (`PASS`); otherwise print filename + `"needs history clean-up"` | from SDD (SDD 3.5) |
| **N7c** | `git check-ignore -q` on `.env`, `venv/`, `db.sqlite3`, `node_modules/`, `dist/`, `logs/audit.log` | All ignored (`PASS`) | my decision |
| **N7d** | Inspect `backend-service/config/settings.py` for `SECRET_KEY`, DB `USER`, DB `PASSWORD` | Read from env vars (`env(`), print line numbers only (`PASS`) | from SDD (SDD 3.5) |
| **N8** | Run `manage.py check --deploy` and read security settings via Django | `INFO` warning count, IDs, 6–10 word summaries, and current boolean/int values as a security settings to-do list | my decision |

---

### 2. How to Run

Run from the project root (the Django dev server does not need to be running; PostgreSQL must be reachable for `N6`):

```powershell
cd C:\Projects\emg-rehab-dashboard
.\web\scripts\test_nonfunctional_db_git.ps1
```

---

### 3. Execution Results (Real Run)

- **PowerShell 5.1 syntax check**: Passed (`PS syntax OK`).
- **Script execution (`8 passed, 0 failed, 13 info`, exit code `0`)**:
  - `N6-Patient`: `PASS` (`total=5 hashed=5 plain=0`)
  - `N6-Physiotherapist`: `PASS` (`total=2 hashed=2 plain=0`)
  - `N6-AuthUser`: `PASS` (`total=1 hashed=1 plain=0`)
  - `N6-Hasher`: `PASS` (`django.contrib.auth.hashers.PBKDF2PasswordHasher`)
  - `N7a`: `PASS` (`0 matches` in `git ls-files`)
  - `N7b`: `PASS` (`0 matches` in `git log --all`)
  - `N7c`: `PASS` (`9 paths ignored` via `git check-ignore`)
  - `N7d`: `PASS` (`lines: SECRET_KEY=27 USER=98 PASSWORD=99`)

---

### 4. Security Settings Card To-Do List (`N8` Output)

- **`manage.py check --deploy`**: `5` warnings (`INFO`):
  - `security.W004` — Enable HSTS header to enforce HTTPS connections
  - `security.W008` — Redirect all HTTP traffic to HTTPS in production
  - `security.W012` — Set SESSION_COOKIE_SECURE so cookies require HTTPS
  - `security.W016` — Set CSRF_COOKIE_SECURE so CSRF cookie requires HTTPS
  - `security.W018` — Turn DEBUG off before deploying to production
- **Current settings (`INFO`)**:
  - `DEBUG`: `True`
  - `SECURE_SSL_REDIRECT`: `False`
  - `SECURE_HSTS_SECONDS`: `0`
  - `SESSION_COOKIE_SECURE`: `False`
  - `CSRF_COOKIE_SECURE`: `False`
  - `corsheaders_installed`: `True`
  - `CSP_configured`: `False`

---

### 5. Design Choices

| Decision | Source | Notes |
|---|---|---|
| Enforce PBKDF2 password hashing and environment-variable secret/DB configuration | from SDD | SDD 3.5 (password hashing and key/secret management). |
| Query only aggregate counts (`total`, `hashed`, `plain`) and print line numbers only in `N7d` | my decision | Ensures no password, hash, or secret value is ever printed to stdout. |
| Pass trailing slashes (`venv/`, `node_modules/`, `dist/`) to `git check-ignore -q` | my decision | Matches directory-only rules in `.gitignore` when folders are absent at repo root. |
| Report `manage.py check --deploy` warnings and security flags as `INFO` | my decision | Produces a non-blocking to-do list for the production security settings card. |

---

### 6. Files

- `scripts/test_nonfunctional_db_git.ps1` (new)
- `docs/REPORT_nonfunctional_backend.md` (updated with Stage 2)

---

## Stage 3: One command and the test plan

### 1. What was added
- scripts/run_nonfunctional_backend.ps1: runs the HTTP checks and the database and Git checks, prints a title for each part, and prints one "TOTAL" line.
- docs/NONFUNCTIONAL_TEST_PLAN.md: the test plan and results table with 18 requirements.

### 2. How to run
Terminal 1 (backend running): cd backend-service, activate venv, python manage.py runserver
Terminal 2 (project root): .\web\scripts\run_nonfunctional_backend.ps1 -PhysioUsername dr_lina -PatientUsername qusai22 -PatientId 2 -LockoutUsername omar31
The script prints the command to unlock the lockout user afterwards.

### 3. Design choices
| Decision | Source | Notes |
|---|---|---|
| The 18 requirements and their limits (5 s, 3 s, 15 min token, lockout after 5 failures, 3 clicks, 30 min) | from RAD / SDD | RAD 3.3 and SDD 3.5 |
| One command that runs both scripts and prints the unlock command | my decision | Makes the demonstration and the video simple |
| Results written only for items that were really run; all others marked "Not tested yet" | my decision | Avoids claiming results that do not exist |
| Local numbers are marked "repeat after deployment" | my decision | A local computer is faster than a real server |

### 4. Files
- scripts/run_nonfunctional_backend.ps1 (new)
- docs/NONFUNCTIONAL_TEST_PLAN.md (new)
- docs/REPORT_nonfunctional_backend.md (updated)