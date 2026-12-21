## Summary

This report covers the task "Serve dashboard from backend". It is done in stages.

- Stage 1 (done): the Backend Service (Django) now serves the built React dashboard from
  `web/web-dashboard/dist`. One address (for example `http://127.0.0.1:8000/`) serves both the
  dashboard pages and the API.
- `/api/...` and `/admin/...` work exactly as before. No API code was changed.
- CSP, CORS, cookie, HTTPS and the other security settings were not changed. The built dashboard
  works under the current CSP, so no CSP change is needed.
- No new dependencies. `requirements.txt` was not changed.
- Tests: 17 new tests pass. The full backend suite passes (184 tests).

## Stage 1: Serving the built dashboard from Django

**What was built**

- `web/backend-service/config/dashboard.py`: a small view, `serve_dashboard`, that returns files
  with Django's `FileResponse`. It is its own module in the project package `config`, not inside
  an app. (my decision)
- `web/backend-service/config/urls.py`: one new route, added last. Its pattern never matches
  `api` or `admin` (with or without a trailing slash), so all API and admin routes match first.
  (my decision)
- `web/backend-service/config/settings.py`: one new setting, `DASHBOARD_DIST_DIR`. It is read
  from the environment variable `DASHBOARD_DIST_DIR` with `env()` and a default of
  `web/web-dashboard/dist` (next to the backend folder). The code does not open the `.env` file
  for this. (my decision)
- `web/backend-service/config/test_dashboard_serving.py`: 17 new tests.

**Why one address for dashboard and API**

- The browser loads the dashboard pages from the Backend Service at start-up. (from SDD, 3.7)
- The dashboard is packaged as built files that the backend serves. (from RAD, 3.3)

**How a request is answered**

| Request | Answer | Cache-Control |
|---|---|---|
| `/` | `index.html` | `no-cache` |
| A real file under `/assets/` (hashed names) | the file | `public, max-age=31536000, immutable` |
| A missing file under `/assets/` | 404, plain text, never `index.html` | none |
| Another real file in dist (for example `/favicon.svg`) | the file | `no-cache` |
| Any other path (for example `/login`, `/patients/17`) | `index.html` (SPA fallback) | `no-cache` |
| A path with `..`, `\`, `:` or a NUL byte | 404 | none |
| `/api/...`, `/admin/...` | unchanged (Django's own views and 404s) | unchanged |
| Any path when dist or `index.html` is missing | 404 with a short message that says to run `npm run build` or set `DASHBOARD_DIST_DIR` | none |

- Hashed asset files get a 1-year immutable cache, and `index.html` gets `no-cache`, so a new
  build is picked up at once. (my decision, following the task's requirements)
- The SPA fallback lets the React router handle a page refresh on any dashboard route.
  (my decision, following the task's requirements)
- Only GET and HEAD are allowed on dashboard routes. Other methods get 405. (my decision)
- Content types for `.js`, `.css`, `.html`, `.svg` and other common files are set explicitly.
  On Windows, Python's `mimetypes` reads the registry, which can map `.js` to `text/plain`, and
  a browser then refuses to run the script. (my decision)

**Path traversal protection** (my decision)

- Any path with a `..` segment, a backslash, a `:` (drive letters, Windows alternate data
  streams) or a NUL byte is refused with 404 before the file system is touched.
- Every remaining path is then resolved, and the result must still be inside the dist folder.
  This also blocks absolute paths and symbolic links that point outside the folder.
- Encoded forms are covered: `%2e%2e`, `%2E%2E`, `..%2f`, `..%5c` and double-encoded
  `%252e%252e`. I checked that the test client sends these paths to the view without cleaning
  them up first (for example `/%2e%2e/secret.txt` reaches the view as `/../secret.txt`).

**If the dist folder does not exist** (my decision, following the task's requirements)

- The backend starts normally. The setting is only a path, and nothing reads it at start-up.
- Dashboard routes return a 404 with a short message. API and admin routes are not affected
  (covered by tests).

**Why WhiteNoise was not used** (my decision)

- WhiteNoise would be a new dependency and a new middleware entry. It still has no SPA
  fallback, so a small view would be needed anyway.
- Its own rules for which files count as hashed, and how `index.html` is cached, would need
  extra settings to match the exact cache and 404 rules above.
- This system is small and has few users, so one view of about 40 lines covers every rule and
  is easy to test.
- Possible later option: if gzip/brotli compression or higher static-file throughput is needed
  in production, WhiteNoise can be added for `/assets/`, with this view kept for the SPA
  fallback. Another option is to let a reverse proxy serve `dist`.

**Security settings** (my decision, following the task's requirements)

- CSP, CORS, cookies, HSTS and the other headers were not changed. Dashboard responses carry
  the same CSP, `X-Content-Type-Options`, `X-Frame-Options` and `Referrer-Policy` headers as
  API responses (covered by a test).
- The built `index.html` loads only external files from `/assets/` (one module script and one
  stylesheet). There is no inline script or style tag. The bundles contain no `eval`,
  `new Function` or injected `<style>` elements, and no external hosts (the only URLs are SVG
  namespaces and links in library error messages). So `script-src 'self'` and
  `style-src 'self'` allow the dashboard, and no CSP change is needed.
- The `dist` folder stays out of Git. It is ignored by the root `.gitignore` (`dist/`). No built
  files were added.

**Tests** (`config/test_dashboard_serving.py`, temporary dist folder, no database)

- Index served at `/`, with the `no-cache` header.
- SPA fallback on `/patients/1`, `/login` and `/patients/17/sessions`.
- Asset served with the 1-year immutable cache and a JavaScript content type.
- Missing asset (`/assets/missing-xyz.js`, `/assets/`, `/assets`) returns 404, not index.
- HEAD allowed and POST refused (405).
- Security headers are still present on dashboard responses.
- Path traversal: 12 raw and encoded URLs, absolute paths, and direct calls to the view. None
  return the secret file that the test places outside dist.
- `/api/auth/login/` still reaches the login view (405 on GET). Unknown `/api/...` URLs still
  return 404, not index. `/admin/login/` returns 200, and `/admin` still redirects to `/admin/`.
- Missing dist: the dashboard returns the clear 404 message, and the API and admin still work.

**Results**

- New tests: 17 run, all pass.
- Full suite (`python manage.py test` in `web/backend-service`): 184 run, all pass.
- `npm run build` in `web/web-dashboard`: success. It produced `index.html` and four hashed
  files in `assets/`.
- Manual check through `http://127.0.0.1:8000/` only (no Vite server):
  - `/`, `/login` and `/patients/17` returned 200 `text/html` with `no-cache`.
  - `/assets/index-*.js` returned 200 `text/javascript` with the immutable cache.
  - `/assets/nope.js`, `/assets/../settings.py` and `/%2e%2e/config/settings.py` returned 404.
  - `/api/auth/login/` (GET) returned 405 JSON. `/admin/login/` returned 200.
  - Headless Microsoft Edge loaded `/login`. React rendered the login form ("Welcome back",
    username and password fields, "Log in" button), and the browser log had no CSP errors.
  - Login: the dashboard calls the API with a relative URL (`baseURL: ""`), so in this setup it
    calls the same address. A login request with a made-up account returned
    `401 {"detail":"Invalid username or password."}` through the same address. A successful
    login with a real account was not tested, because no real credentials were used in this
    check.

**Notes**

- The venv's `activate` scripts still hold the old path from before the folders moved
  (`backend-service\venv`, not `web\backend-service\venv`). Running
  `venv\Scripts\python.exe` directly works. Re-creating the venv in its new folder would fix
  `activate`.
