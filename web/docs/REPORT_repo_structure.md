## Summary

This report documents the repository folder reorganization where `backend-service/`, `web-dashboard/`, and `database/` were moved under a top-level `web/` folder, leaving three top-level subsystem folders (`web/`, `game-application/`, and `sensing-unit/`). All affected paths in `README.md` and the helper PowerShell scripts were updated to match the new layout.

## Stage 1: Moving folders into web/

**What changed and why:**
- `README.md`: Updated the repository structure list to show the three top-level subsystem folders (`sensing-unit/`, `game-application/`, `web/`) with `web/backend-service/`, `web/web-dashboard/`, and `web/database/` inside `web/`, and added a table mapping the five SDD subsystems to these folders.
- `scripts/run_nonfunctional_backend.ps1`: Updated the unlock instruction on line 14 from `backend-service` to `web\backend-service` so the manual command points to the moved Django project.
- `scripts/test_nonfunctional_db_git.ps1`: Updated the default `$PythonExe` path (`web\backend-service\venv\Scripts\python.exe`), `$backendDir` (`web\backend-service`), and the `.env`, `venv/`, and `logs/audit.log` paths in `$ignoreTargets` (`web/backend-service/...`) while keeping `$ProjectRoot` pointing to the repository root (`Split-Path -Parent $PSScriptRoot`).

**Design choices:**

| Choice | Label | Notes |
|---|---|---|
| Five subsystems (`Sensing Unit`, `Game Application`, `Backend Service`, `Web Dashboard`, `Database`) and their responsibilities | from SDD | SDD section 3.2 defines the five subsystems and their roles. |
| Three top-level subsystem folders (`sensing-unit/`, `game-application/`, `web/`) | my decision | Requested by the professor to group the web-related subsystems together. |
| Placing `database/` inside `web/` (`web/database/`) | my decision | Only the Backend Service interacts with the database (SDD 3.2). |
