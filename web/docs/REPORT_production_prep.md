## Summary

Production preparation. Stages 1 and 2 are done.

**Stage 1 (Dependencies).** `web/backend-service/requirements.txt` is ready for a Linux host that runs `pip install -r requirements.txt` and then gunicorn.

- The file is UTF-8 without a BOM, with LF line endings.
- `django-axes` was removed because nothing used it.
- `gunicorn==27.0.1` is skipped on Windows (`sys_platform != "win32"`).
- A clean install in a temporary venv worked, `manage.py check` found no issues, and the test suite passed.

**Stage 2 (Production settings and static files).**

- WhiteNoise 6.12.0 serves `/static/` (Django admin and DRF files) from `STATIC_ROOT` (`web/backend-service/staticfiles`). Files have hashed names, so they get a long, immutable cache.
- The dashboard is still served by its own view, including the SPA fallback.
- The dashboard catch-all route no longer answers `/static/...`. A missing static file is a normal 404, never `index.html`.
- `collectstatic` was run once and works: 157 files copied, 453 post-processed. The folder is in `.gitignore`.
- An optional `DATABASE_URL` (with `?sslmode=require` support) is used when it is set. Otherwise the `DB_*` variables work exactly as before. No new library was needed.
- New file `web/backend-service/.env.example` lists every environment variable the backend reads, with fake placeholder values only. `git check-ignore` confirms that `.env.example` is not ignored and `.env` still is.
- `check --deploy` with fake production values shows 2 warnings, both about HSTS. They were not fixed because HTTPS settings are out of scope (details below).
- 8 new tests were added. The full suite passes: 192 tests, OK.

## Stage 1: Dependencies

**Changes to requirements.txt**

| Package | Before | After |
|---|---|---|
| File encoding | UTF-16 LE, CRLF | UTF-8 without BOM, LF (the content is plain ASCII) |
| django-axes | `django-axes==9.0.0` | removed |
| gunicorn | not listed | `gunicorn==27.0.1; sys_platform != "win32"` |
| All other packages | pinned | same pins, unchanged |

(Stage 2 later added `whitenoise==6.12.0`. See below.)

**django-axes usage check.** I searched all of `web/backend-service` except `venv` for "axes" (case-insensitive): settings, application code, tests, migrations and README. I ran two searches: one that follows `.gitignore` and one that ignores it. The only match was the line in `requirements.txt`. `INSTALLED_APPS`, `MIDDLEWARE` and `AUTHENTICATION_BACKENDS` do not mention it. The local `db.sqlite3` (git-ignored) has no `axes_*` tables either. So the package was removed. The project's existing venv still has `django-axes` installed, because the task said not to install or uninstall anything there in Stage 1. That does not affect the result.

**gunicorn version.** `pip index versions gunicorn` showed 27.0.1 as the latest stable release.

**Clean install verification.**

1. I created a new venv in the session's temporary folder, outside the repository. It used the same base Python as the project venv (3.14.6).
2. `pip install -r requirements.txt` worked. gunicorn was skipped because of the Windows marker.
3. `settings.py` loads `BASE_DIR / ".env"` with setdefault. To make sure the real `.env` could not fill in any missing variable, I copied only the git-tracked backend files into a temporary folder, so there was no `.env`, no `venv` and no `db.sqlite3`.
4. In that copy I ran `python manage.py check` with fake `SECRET_KEY`, `JWT_SIGNING_KEY`, `DEBUG=True` and fake `DB_*` values, set only for that command. Result: no issues.
5. I deleted the temporary venv and the copy afterwards.

**Regression check.** `python manage.py test` in the existing venv ran 184 tests, result OK. gunicorn was not run on this Windows PC.

**Design choices**

- **Pin gunicorn to exactly 27.0.1 (`==`).** This matches the exact pins already in the file. (my decision)
- **Use the marker `sys_platform != "win32"` for gunicorn.** A Windows developer install skips it, and Linux hosts install it. (my decision)
- **Keep the packages in alphabetical order.** (my decision)
- **Run the clean `check` on a copy of the git-tracked files**, so the real `.env` could not fill in values. (my decision)
- **Write the file as plain ASCII (valid UTF-8 without a BOM) with LF endings.** (my decision)

## Stage 2: Production settings and static files

**Changed files**

| File | Change |
|---|---|
| `web/backend-service/requirements.txt` | added `whitenoise==6.12.0` (latest stable from `pip index versions whitenoise`), in alphabetical order; also installed in the existing venv |
| `web/backend-service/config/settings.py` | WhiteNoise middleware, `STATIC_ROOT`, `STORAGES`, optional `DATABASE_URL` |
| `web/backend-service/config/urls.py` | the catch-all dashboard route also excludes `static/` |
| `.gitignore` (root) | added `staticfiles/` |
| `web/backend-service/.env.example` | new file |
| `web/backend-service/config/test_production_settings.py` | new file, 8 tests |

**Static files (WhiteNoise for /static/ only)**

- `whitenoise.middleware.WhiteNoiseMiddleware` sits directly after `SecurityMiddleware`. All other middleware is in the same order as before: CORS first, then Security, WhiteNoise, CSP, Sessions, Common, CSRF, Auth, Messages, X-Frame-Options.
- `SecurityMiddleware` runs before WhiteNoise, so the HTTPS redirect, HSTS, `nosniff` and `Referrer-Policy` still apply to `/static/`. A test checks `nosniff`.
- WhiteNoise answers before the CSP and X-Frame-Options middleware, so `/static/` responses (CSS, JS, images, not HTML pages) do not carry those two headers. This is normal for WhiteNoise. Admin HTML pages still get them.
- `STATIC_ROOT = BASE_DIR / "staticfiles"`, which is `web/backend-service/staticfiles`.
- `STORAGES["staticfiles"]` uses `whitenoise.storage.CompressedManifestStaticFilesStorage`. `collectstatic` writes hashed names (for example `admin/css/base.6398cd16ee3d.css`) and gzip copies. WhiteNoise serves hashed files with `Cache-Control: max-age=315360000, public, immutable`.
- When `DEBUG=True` (local development), Django links to the unhashed names, so `runserver` works without collectstatic.
- When the command line contains `test`, the plain `StaticFilesStorage` is used instead. Tests run with `DEBUG` off and without collectstatic, and the manifest storage would make every admin page fail. The new static tests set the production storage themselves. The same `"test" in sys.argv` pattern is already used for `LOGGING`.
- Deploy step: `python manage.py collectstatic --noinput` must run on every deploy, before gunicorn starts. Without it, admin pages fail when `DEBUG` is off.
- `.gitignore` now has `staticfiles/`. `git check-ignore` confirms that `web/backend-service/staticfiles/...` is ignored.
- CSP, CORS, cookie and HTTPS settings were not changed.

**collectstatic run.** I ran `python manage.py collectstatic --noinput` once into `STATIC_ROOT` with the existing venv. I passed fake keys, `DEBUG=True` and fake `DB_*` values explicitly for that command. Result: "157 static files copied to '...\web\backend-service\staticfiles', 453 post-processed". The folders `admin/` and `rest_framework/` and the manifest `staticfiles.json` were created. The folder is not committed.

**Catch-all route.** The dashboard pattern in `config/urls.py` is now `^(?!(?:api|admin|static)(?:/|$))(?P<path>.*)$`.

- `/static/...` never reaches the dashboard view. An existing file is served by WhiteNoise, and a missing file gets Django's normal 404.
- Only the whole segment `static` is excluded. `/statistics` or `/static-help` still go to the SPA fallback.
- To check that the test really protects this, I removed `static` from the pattern for a moment. `test_missing_static_file_is_404_not_index` then failed (200 instead of 404). After I put the pattern back, it passed.

**DATABASE_URL**

- If `DATABASE_URL` is set and not empty, `DATABASES["default"] = env.db_url("DATABASE_URL")`. django-environ 0.14.0, which is already a dependency, turns `postgres://user:password@host:5432/name?sslmode=require` into the PostgreSQL engine with `OPTIONS = {"sslmode": "require"}`. No new library was needed.
- If it is not set or empty, the old block with `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` and `DB_PORT` is used without any change. Those variables stay required in that case, as before.

**.env.example.** It lists every variable that `config/settings.py` reads: `SECRET_KEY`, `JWT_SIGNING_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `USE_HTTPS`, `HSTS_SECONDS`, `TRUST_PROXY_HTTPS`, `CORS_ALLOWED_ORIGINS`, `DATABASE_URL`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DASHBOARD_DIST_DIR`. I found no other environment reads in the backend; `DJANGO_SETTINGS_MODULE` is set by `manage.py`, `wsgi.py` and `asgi.py` themselves. Each variable has a short comment saying what it does and whether it is required. All values are fake placeholders such as `change-me-...` or `db.example.invalid`. `DATABASE_URL` and `DASHBOARD_DIST_DIR` are commented out, so copying the file to `.env` keeps the `DB_*` behavior and the default dist folder. `git check-ignore` showed that `.env.example` is not ignored (exit 1) and `.env` still is (`.gitignore:223:.env`).

**check --deploy.** I ran `python manage.py check --deploy` with fake production values set only for that command, the same way `production_env()` does: fresh random `SECRET_KEY` and `JWT_SIGNING_KEY`, `DEBUG=False`, `USE_HTTPS=True` and `ALLOWED_HOSTS=testserver`. I also set every other variable explicitly (fake `DATABASE_URL`, fake `DB_*`, `HSTS_SECONDS`, `TRUST_PROXY_HTTPS`, `CORS_ALLOWED_ORIGINS`), so no value came from `.env`. Result: "2 issues (1 silenced)". The silenced one is the existing `mail.E001`.

| Warning | Fixed? | Reason |
|---|---|---|
| `security.W005`: `SECURE_HSTS_INCLUDE_SUBDOMAINS` is not True | No | This is an HTTPS setting (out of scope for this task), and it would force HTTPS on every subdomain of a domain we do not control yet. |
| `security.W021`: `SECURE_HSTS_PRELOAD` is not True | No | This is an HTTPS setting (out of scope), and preload is hard to undo. It should only be decided once the final domain is known. |

No warning was safe to fix inside this stage's scope, so no settings were changed because of `check --deploy`.

**Tests.** New file `config/test_production_settings.py`, with 8 tests. They use temporary folders and fake values only.

- `test_collectstatic_wrote_hashed_files`: runs a real `collectstatic` into a temporary `STATIC_ROOT` with the production storage. Hashed files and the manifest exist.
- `test_static_file_served_with_long_cache`: the hashed `admin/css/base.css` is served with status 200, `text/css`, `immutable` and max-age of at least 1 year.
- `test_static_file_keeps_security_middleware_headers`: `/static/` still gets `nosniff`.
- `test_missing_static_file_is_404_not_index`: `/static/admin/css/does-not-exist.css`, `/static/does-not-exist.js`, `/static/` and `/static` all return 404 and never the dashboard `index.html`.
- `test_dashboard_still_works`: `/` returns `index.html` with `no-cache`, and `/assets/app-abc123.js` is served (temporary dist folder).
- `test_spa_fallback_still_works_for_names_starting_with_static`: `/patients/17`, `/statistics` and `/static-help` still get `index.html`.
- `test_database_url_is_used_when_set`: in a subprocess, a fake `DATABASE_URL` wins over fake `DB_*` values, including `sslmode=require`.
- `test_db_vars_are_used_when_database_url_is_not_set`: in a subprocess, with `DATABASE_URL=""`, the fake `DB_*` values are used and there is no `sslmode`.

Results: the 8 new tests ran OK. The full suite (`python manage.py test` from `web/backend-service`) ran 192 tests in 229 s, result OK.

**Design choices**

- **WhiteNoise only for `/static/`.** The existing dashboard view keeps serving the dashboard and the SPA fallback. (my decision)
- **Optional `DATABASE_URL`, with the `DB_*` behavior unchanged when it is not set.** (my decision)
- **All configuration and secrets come from environment variables. `.env.example` documents them with fake values only, and the real `.env` stays out of git.** (from SDD, 3.5 secrets in environment variables)
- **The backend still refuses to start on a wrong production configuration.** These guards were not changed, and `.env.example` explains which variables they check. (from SDD, 3.7 boundary conditions)
- **WhiteNoise middleware directly after `SecurityMiddleware`**, so the HTTPS redirect and HSTS run first. (my decision)
- **`CompressedManifestStaticFilesStorage` (hashed names) instead of a long cache on unhashed names.** A Django upgrade then never leaves stale admin files in browsers. (my decision)
- **Plain `StaticFilesStorage` when running tests**, using the `"test" in sys.argv` pattern already used for `LOGGING`. (my decision)
- **Exclude the `static` segment in the catch-all regex instead of building the pattern from `STATIC_URL`.** `STATIC_URL` is a fixed `static/` in this project, and the regex stays easy to read next to `api` and `admin`. (my decision)
- **An empty `DATABASE_URL` counts as not set.** An empty value on a hosting platform then falls back to `DB_*` instead of failing to parse. (my decision)
- **`DATABASE_URL` and `DASHBOARD_DIST_DIR` are commented out in `.env.example`**, so a copied file behaves like today's setup. (my decision)
- **`whitenoise.runserver_nostatic` was not added to `INSTALLED_APPS`.** Local `runserver` keeps Django's own static handling, so nothing changes locally. (my decision)
- **`security.W005` and `security.W021` were left unfixed**, because the HTTPS settings were out of scope. (my decision)
