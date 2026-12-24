# A sEMG Based Interactive Game for Rehabilitation

Web part of the EMG Biofeedback Rehabilitation Game System. Physiotherapists use it to register patients and follow their rehabilitation progress remotely.

## Repository structure
The repository is organized into three top-level subsystem folders (`sensing-unit/`, `game-application/`, and `web/`):

- `sensing-unit/` - Sensing Unit: analog front-end and ESP32 firmware
- `game-application/` - Game Application: Unity game
- `web/` - Web platform:
  - `web/backend-service/` - Backend Service: Django REST API (API Layer, Authentication, Patient Management, Session Management, Progress Calculation, Data Access)
  - `web/web-dashboard/` - Web Dashboard: React app (pages, API client, session handler)
  - `web/database/` - Database: PostgreSQL schema
  - `web/docs/` - Web part documentation: test plan, project context and task reports
  - `web/scripts/` - PowerShell test scripts for the backend (run them from the repository root)

| SDD Subsystem | Folder |
|---|---|
| Sensing Unit | `sensing-unit/` |
| Game Application | `game-application/` |
| Backend Service | `web/` (`web/backend-service/`) |
| Web Dashboard | `web/` (`web/web-dashboard/`) |
| Database | `web/` (`web/database/`) |

## How to run
Instructions will be added as each part is built.

## Team
- Mohamad (21SOFT1085)
- Ammar (22COMP1048)
- Kenan (21COMP1073)


Işık University, COMP/SOFT 4902/4912 Graduation Design Project.
