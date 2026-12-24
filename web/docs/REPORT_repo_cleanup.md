# Report: Repository Layout Clean-up

## Summary

- Branch: `dev`. Nothing was committed or pushed. No `.env` file was read, printed or edited.
- **Deleted:** `docs/RAD.pdf` and `docs/SDD_21SOFT1085_22COMP1048_21COMP1073.pdf` were removed from the repo with `git rm`. They were copied first to `C:\Projects\_keep_RAD_SDD`, which is outside the repo, and the SHA-256 hashes of the copies match the originals. `docs/.gitkeep` was also removed because `docs/` became empty.
- **Moved with `git mv`:** the 16 remaining files in `docs/` now live in `web/docs/`, and the 4 `.ps1` files in `scripts/` now live in `web/scripts/`. Git records all 20 as renames (`R`), so their history is kept. The root folders `docs/` and `scripts/` no longer exist.
- **Script fix:** only `web/scripts/test_nonfunctional_db_git.ps1` depended on its own location. It found the repo root as the parent of its folder, which after the move would be `web\` instead of the repo root. It now goes two levels up. The other three scripts use only HTTP URLs or call sibling scripts through `$PSScriptRoot`, so they needed no change.
- **Docs fixed:** `README.md`, plus run commands and paths in 4 files under `web/docs/` where the old path would make an instruction wrong.
- **Tests:** `python manage.py check` found no issues. `python manage.py test` ran 192 tests, all passed (OK).

## Stage 1: Check

- `git status`: "On branch dev. Your branch is up to date with 'origin/dev'. nothing to commit, working tree clean".
- Tracked files before the change: `docs/` had 19 files (`.gitkeep`, 2 PDFs and 16 `.md`), and `scripts/` had 4 `.ps1` files.
- Search: `grep -rnI -E 'docs/|docs\\|scripts/|scripts\\|RAD\.pdf|SDD_'` over the whole repo. It skipped `venv`, `node_modules`, `dist`, `staticfiles`, `.git` and `.env*`. It found 51 lines in 12 files. Paths are as they were before the move. Long lines are cut at 150 characters.
- No file under `web/backend-service`, `web/web-dashboard`, `web/database`, `sensing-unit` or `game-application` mentioned these paths.

| File | Line | Text |
|---|---|---|
| `.gitignore` | 73 | docs/_build/ |
| `.gitignore` | 108 | #   https://python-poetry.org/docs/basic-usage/#commit-your-poetrylock-file-to-version-control |
| `.gitignore` | 169 | # mkdocs/Zensical documentation |
| `docs/NONFUNCTIONAL_TEST_PLAN.md` | 7 | \| 1 \| Session upload within 5 s \| RAD 3.3 Performance \| scripts/test_nonfunctional_backend.ps1, check N1a (10 uploads timed) \| PASS: min 131 ms, ... |
| `docs/NONFUNCTIONAL_TEST_PLAN.md` | 9 | \| 3 \| Passwords stored hashed (PBKDF2-SHA256) \| SDD 3.5, RAD 3.3 Legal \| scripts/test_nonfunctional_db_git.ps1, check N6 \| PASS: patients 5 of 5,... |
| `docs/NONFUNCTIONAL_TEST_PLAN.md` | 13 | \| 7 \| No access to another user's data; "not found" for foreign records \| SDD 3.5, RAD 3.3 Legal \| scripts/test_session_api.ps1 checks 18 and 19; ... |
| `docs/PROJECT_CONTEXT.md` | 63 | └── docs/                    RAD, SDD, diagrams, reports |
| `docs/PROJECT_CONTEXT.md` | 132 | 4. Work only inside 'backend-service/' and 'docs/'. Do not touch the other subsystem folders. |
| `docs/REPORT_frontend_patients.md` | 784 | - [ ] The report headings 'Summary' and 'Stage 1' to 'Stage 7' each appear once (check with 'Select-String -Path docs\REPORT_frontend_patients.md -Pat... |
| `docs/REPORT_nonfunctional_backend.md` | 5 | This task tests the non-functional requirements of the web part (RAD 3.3, SDD 3.5). Stage 1 added HTTP checks (upload speed, lockout, token life, atta... |
| `docs/REPORT_nonfunctional_backend.md` | 11 | ### 1. Checks Covered ('scripts/test_nonfunctional_backend.ps1') |
| `docs/REPORT_nonfunctional_backend.md` | 40 | .\scripts\test_nonfunctional_backend.ps1 -PhysioUsername <physio username> -PatientUsername <patient username> -PatientId <number> -LockoutUsername om... |
| `docs/REPORT_nonfunctional_backend.md` | 57 | \| Windows PowerShell 5.1 'Invoke-WebRequest -UseBasicParsing' with 'try/catch' and '[System.Diagnostics.Stopwatch]' \| my decision \| Matches 'script... |
| `docs/REPORT_nonfunctional_backend.md` | 66 | - 'scripts/test_nonfunctional_backend.ps1' (new) |
| `docs/REPORT_nonfunctional_backend.md` | 67 | - 'docs/REPORT_nonfunctional_backend.md' (new) |
| `docs/REPORT_nonfunctional_backend.md` | 74 | ### 1. Checks Covered ('scripts/test_nonfunctional_db_git.ps1') |
| `docs/REPORT_nonfunctional_backend.md` | 94 | .\scripts\test_nonfunctional_db_git.ps1 |
| `docs/REPORT_nonfunctional_backend.md` | 146 | - 'scripts/test_nonfunctional_db_git.ps1' (new) |
| `docs/REPORT_nonfunctional_backend.md` | 147 | - 'docs/REPORT_nonfunctional_backend.md' (updated with Stage 2) |
| `docs/REPORT_nonfunctional_backend.md` | 154 | - scripts/run_nonfunctional_backend.ps1: runs the HTTP checks and the database and Git checks, prints a title for each part, and prints one "TOTAL" li... |
| `docs/REPORT_nonfunctional_backend.md` | 155 | - docs/NONFUNCTIONAL_TEST_PLAN.md: the test plan and results table with 18 requirements. |
| `docs/REPORT_nonfunctional_backend.md` | 159 | Terminal 2 (project root): .\scripts\run_nonfunctional_backend.ps1 -PhysioUsername dr_lina -PatientUsername qusai22 -PatientId 2 -LockoutUsername omar... |
| `docs/REPORT_nonfunctional_backend.md` | 171 | - scripts/run_nonfunctional_backend.ps1 (new) |
| `docs/REPORT_nonfunctional_backend.md` | 172 | - docs/NONFUNCTIONAL_TEST_PLAN.md (new) |
| `docs/REPORT_nonfunctional_backend.md` | 173 | - docs/REPORT_nonfunctional_backend.md (updated) |
| `docs/REPORT_overview_gaps.md` | 49 | - 'docs/REPORT_overview_gaps.md': this report. |
| `docs/REPORT_overview_gaps.md` | 127 | - 'docs/REPORT_overview_gaps.md': this section and one Summary bullet. |
| `docs/REPORT_overview_gaps.md` | 182 | - This closes the open point in 'docs/REPORT_frontend_patients.md', which said the link "comes in |
| `docs/REPORT_overview_gaps.md` | 196 | - 'docs/REPORT_overview_gaps.md': this section and one Summary bullet. |
| `docs/REPORT_overview_gaps.md` | 272 | '@ \| Add-Content -Path docs/REPORT_overview_gaps.md -Encoding utf8 |
| `docs/REPORT_overview_gaps.md` | 273 | Select-String -Path docs/REPORT_overview_gaps.md -Pattern "^## " |
| `docs/REPORT_patientapi.md` | 1271 | - [ ] The report headings 'Stage 1' to 'Stage 8' each appear once (check with 'Select-String -Path docs\REPORT_patientapi.md -Pattern "^## Stage"'). |
| `docs/REPORT_patient_overview.md` | 17 | - 'docs/REPORT_patient_overview.md' |
| `docs/REPORT_patient_overview.md` | 65 | - 'docs/REPORT_patient_overview.md' (new) |
| `docs/REPORT_patient_overview.md` | 115 | - 'docs/REPORT_patient_overview.md' (updated with Stage 2) |
| `docs/REPORT_patient_overview.md` | 162 | - 'docs/REPORT_patient_overview.md' (updated with Stage 3) |
| `docs/REPORT_patient_overview.md` | 210 | - 'docs/REPORT_patient_overview.md' |
| `docs/REPORT_patient_overview.md` | 248 | - 'docs/REPORT_patient_overview.md' (updated with Stage 5) |
| `docs/REPORT_patient_overview.md` | 291 | - 'docs/REPORT_patient_overview.md' (updated with Summary, Stage 4 restoration, and Stage 6) |
| `docs/REPORT_repo_structure.md` | 9 | - 'scripts/run_nonfunctional_backend.ps1': Updated the unlock instruction on line 14 from 'backend-service' to 'web\backend-service' so the manual com... |
| `docs/REPORT_repo_structure.md` | 10 | - 'scripts/test_nonfunctional_db_git.ps1': Updated the default '$PythonExe' path ('web\backend-service\venv\Scripts\python.exe'), '$backendDir' ('web\... |
| `docs/REPORT_security_settings.md` | 8 | - **Stage 1** checked the starting state against the SDD and RAD, which were read from the PDFs in 'docs/'. HTTPS settings, CSP and CSRF protection on... |
| `docs/REPORT_security_settings.md` | 273 | - Before this change, 'scripts/' and 'docs/' were searched. No script or test refreshes or logs out a physiotherapist through the body. The 4 scripts ... |
| `docs/REPORT_security_settings.md` | 571 | - Untracked: 'backend-service/config/subprocess_helpers.py', 'backend-service/config/test_cors.py', 'backend-service/config/test_https_settings.py', '... |
| `docs/REPORT_sessionapi.md` | 337 | - 'docs/REPORT_sessionapi.md' |
| `docs/REPORT_sessionapi.md` | 354 | The end-to-end script [test_session_api.ps1](file:///c:/Projects/emg-rehab-dashboard/scripts/test_session_api.ps1) runs 20 sequential HTTP checks agai... |
| `docs/REPORT_sessionapi.md` | 366 | .\scripts\test_session_api.ps1 -PhysioUsername <physio username> -PatientUsername <patient username> -PatientId <number> |
| `docs/REPORT_sessionapi.md` | 374 | - **PowerShell script ('scripts/test_session_api.ps1')**: Verified PowerShell 5.1 syntax ('PS syntax OK'). The live HTTP run was **not** executed agai... |
| `docs/REPORT_sessionapi.md` | 404 | - 'docs/REPORT_sessionapi.md' |
| `docs/REPORT_sessionapi.md` | 405 | - 'scripts/test_session_api.ps1' |
| `README.md` | 14 | - 'docs/' - RAD, SDD and diagrams |

## Stage 2: Remove RAD and SDD from the repo

1. Created `C:\Projects\_keep_RAD_SDD` and copied both PDFs into it with `cp -p`.
2. Confirmed that both copies exist and are identical to the originals:

| File | Size (bytes) | SHA-256 (original = copy) |
|---|---|---|
| `RAD.pdf` | 1988426 | `0b15f10e18725ef8a6683c5d5acb25b86f413629a52e82c3c9ff0608e1d213c4` |
| `SDD_21SOFT1085_22COMP1048_21COMP1073.pdf` | 1063023 | `246cc58fa3112790b80c7569df5fd1dcf50ed33cd8e5576e57d64e534689450b` |

3. Ran `git rm docs/RAD.pdf docs/SDD_21SOFT1085_22COMP1048_21COMP1073.pdf`.

Note: the PDFs are still in Git history (older commits). Removing them from history would need a history rewrite, which was not part of this task.

## Stage 3: Move files with git mv

Created `web/docs/` and `web/scripts/` and moved each file with `git mv`.

**Moved `docs/` → `web/docs/` (16 files):**
`NONFUNCTIONAL_TEST_PLAN.md`, `PROJECT_CONTEXT.md`, `REPORT_authapi.md`, `REPORT_backend_setup_and_models.md`, `REPORT_frontend_patients.md`, `REPORT_frontend_setup.md`, `REPORT_nonfunctional_backend.md`, `REPORT_nonfunctional_dashboard.md`, `REPORT_overview_gaps.md`, `REPORT_patient_overview.md`, `REPORT_patientapi.md`, `REPORT_production_prep.md`, `REPORT_production_serving.md`, `REPORT_repo_structure.md`, `REPORT_security_settings.md`, `REPORT_sessionapi.md`.

**Moved `scripts/` → `web/scripts/` (4 files):**
`run_nonfunctional_backend.ps1`, `test_nonfunctional_backend.ps1`, `test_nonfunctional_db_git.ps1`, `test_session_api.ps1`.

**Deleted:** `docs/.gitkeep` (`git rm`), because `docs/` was empty after the move. The empty `scripts/` folder left on disk was removed with `rmdir`. Afterwards, `ls docs scripts` reports "No such file or directory" for both.

## Stage 4: Fix paths

**Scripts in `web/scripts`:**

| Script | Path use | Change |
|---|---|---|
| `test_nonfunctional_db_git.ps1` | `$ProjectRoot = Split-Path -Parent $PSScriptRoot`, then `web\backend-service\...` and `git -C $ProjectRoot ...` | **Changed** to `$ProjectRoot = Join-Path $PSScriptRoot "..\.."`, with a short comment. Without this, the root would be `web\` and the script would look for `web\web\backend-service`. The Git checks would also only see `web/`, and `check-ignore` on `web/backend-service/.env` would test the wrong path. The `-ProjectRoot` parameter still means the repo root. |
| `run_nonfunctional_backend.ps1` | `"$scriptDir\test_nonfunctional_backend.ps1"` and `"$scriptDir\test_nonfunctional_db_git.ps1"` (`$scriptDir = $PSScriptRoot`). The unlock hint says "run this in web\backend-service". | No change: the sibling scripts moved with it, and the hint is still correct from the repo root. |
| `test_nonfunctional_backend.ps1` | Only HTTP paths (`$BaseUrl` + `/api/...`) | No change. |
| `test_session_api.ps1` | Only HTTP paths (`$BaseUrl` + `/api/...`) | No change. |

**Root files:**

- `README.md`: replaced the line "`docs/` - RAD, SDD and diagrams" with entries for `web/docs/` and `web/scripts/` under `web/`.
- `.gitignore`: **not changed**. Its only matches are generic template lines: `docs/_build/` (the Sphinx rule, which has no leading slash and matches at any depth), a poetry docs URL and a mkdocs comment. None of them refers to the old folders or the PDFs.

**Files edited under `web/docs/` (only where an old path would make an instruction wrong):**

| File | Line(s) | Reason |
|---|---|---|
| `web/docs/REPORT_nonfunctional_backend.md` | 40, 94, 159 | The run commands `.\scripts\...ps1` from the project root now say `.\web\scripts\...ps1`. |
| `web/docs/REPORT_sessionapi.md` | 366 | The run command `.\scripts\test_session_api.ps1` now says `.\web\scripts\test_session_api.ps1`. |
| `web/docs/NONFUNCTIONAL_TEST_PLAN.md` | 7, 9, 13 | The test plan's "how tested" column now points to `web/scripts/...` so the reference resolves. This is not a `REPORT_*.md` file. |
| `web/docs/PROJECT_CONTEXT.md` | 132 | Working rule 4 ("Work only inside `backend-service/` and `docs/`") now says `web/backend-service/` and `web/docs/`. This is not a `REPORT_*.md` file. |

**Left unchanged on purpose:**

- Lists of "files changed" and descriptions of past work in the old reports (for example `REPORT_patient_overview.md`, `REPORT_overview_gaps.md` lines 49 to 196, `REPORT_repo_structure.md`, `REPORT_security_settings.md` and `REPORT_nonfunctional_backend.md` lines 11 to 173 apart from the run commands). They describe where files were at the time.
- One-off acceptance checks from past tasks: the `Select-String -Path docs\...` checks in `REPORT_frontend_patients.md:784`, `REPORT_patientapi.md:1271` and `REPORT_overview_gaps.md:272-273`.
- `REPORT_sessionapi.md:354`: an absolute `file:///c:/Projects/emg-rehab-dashboard/scripts/test_session_api.ps1` link, which is now broken. It is a link in a description, not an instruction.
- `PROJECT_CONTEXT.md` lines 43 to 64: the folder tree was already out of date before this task. It still shows `backend-service/` at the root, from before the earlier `web/` move. Line 63 still says `docs/` holds the RAD and SDD. Rewriting the tree was outside this task.
- `REPORT_nonfunctional_backend.md:157` says "cd backend-service". That was already outdated by the earlier `web/` move, not by this one.

## Stage 5: Verify

**Backend (from `web/backend-service`, with `venv\Scripts\python.exe`):**

- `python manage.py check`: "System check identified no issues (0 silenced)."
- `python manage.py test`: "Found 192 test(s)." and "Ran 192 tests in 456.814s, OK". **192 of 192 passed.**

**Scripts (none were run, see below):**

- All four scripts parse without errors (PowerShell `Parser.ParseFile`, 0 errors each).
- `test_nonfunctional_db_git.ps1`: I ran the new root and path logic on its own, outside the script:
  - `$ProjectRoot` resolves to `C:\Projects\emg-rehab-dashboard`, which equals `git rev-parse --show-toplevel`.
  - These paths exist (`Test-Path` = True): `web\backend-service\venv\Scripts\python.exe`, `web\backend-service`, `web\backend-service\manage.py` and `web\backend-service\config\settings.py`.
  - `git -C <root> check-ignore -q` returns 0 (ignored) for all six `.env`, `venv/` and `logs/audit.log` targets that the script checks.
- `run_nonfunctional_backend.ps1`: both sibling scripts exist in `web\scripts\` (`Test-Path` = True).
- `test_nonfunctional_backend.ps1` and `test_session_api.ps1`: they use no file paths, only `$BaseUrl` (default `http://127.0.0.1:8000`).

**`git status --short` (staged changes come from `git mv` and `git rm`; `M` means unstaged edits):**

```
 M README.md
D  docs/.gitkeep
D  docs/RAD.pdf
D  docs/SDD_21SOFT1085_22COMP1048_21COMP1073.pdf
RM docs/NONFUNCTIONAL_TEST_PLAN.md -> web/docs/NONFUNCTIONAL_TEST_PLAN.md
RM docs/PROJECT_CONTEXT.md -> web/docs/PROJECT_CONTEXT.md
R  docs/REPORT_authapi.md -> web/docs/REPORT_authapi.md
R  docs/REPORT_backend_setup_and_models.md -> web/docs/REPORT_backend_setup_and_models.md
R  docs/REPORT_frontend_patients.md -> web/docs/REPORT_frontend_patients.md
R  docs/REPORT_frontend_setup.md -> web/docs/REPORT_frontend_setup.md
RM docs/REPORT_nonfunctional_backend.md -> web/docs/REPORT_nonfunctional_backend.md
R  docs/REPORT_nonfunctional_dashboard.md -> web/docs/REPORT_nonfunctional_dashboard.md
R  docs/REPORT_overview_gaps.md -> web/docs/REPORT_overview_gaps.md
R  docs/REPORT_patient_overview.md -> web/docs/REPORT_patient_overview.md
R  docs/REPORT_patientapi.md -> web/docs/REPORT_patientapi.md
R  docs/REPORT_production_prep.md -> web/docs/REPORT_production_prep.md
R  docs/REPORT_production_serving.md -> web/docs/REPORT_production_serving.md
R  docs/REPORT_repo_structure.md -> web/docs/REPORT_repo_structure.md
R  docs/REPORT_security_settings.md -> web/docs/REPORT_security_settings.md
RM docs/REPORT_sessionapi.md -> web/docs/REPORT_sessionapi.md
R  scripts/run_nonfunctional_backend.ps1 -> web/scripts/run_nonfunctional_backend.ps1
R  scripts/test_nonfunctional_backend.ps1 -> web/scripts/test_nonfunctional_backend.ps1
RM scripts/test_nonfunctional_db_git.ps1 -> web/scripts/test_nonfunctional_db_git.ps1
R  scripts/test_session_api.ps1 -> web/scripts/test_session_api.ps1
?? web/docs/REPORT_repo_cleanup.md   (this report)
```

**Could not be verified:**

- None of the scripts was run end to end. `test_nonfunctional_backend.ps1`, `test_session_api.ps1` and `run_nonfunctional_backend.ps1` need a running server and create sessions or lock a user. `test_nonfunctional_db_git.ps1` reads the database and settings through `manage.py shell`. Only its path logic was checked, as described above.
- The renames are recorded by `git mv` but are not committed. Git only shows them as renames in history after the commit, so `git log --follow` could not be checked yet.
