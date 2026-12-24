# Report: Security Settings

## Summary

This task brought the backend's security settings in line with the security requirements of the SDD (§3.5 "Access Control and Security", §3.7 "Boundary Conditions"), in seven stages.

**How it went**
- **Stage 1** checked the starting state against the SDD and RAD, which were read from the PDFs in `docs/`. HTTPS settings, CSP and CSRF protection on the cookie endpoints were missing, CORS was hard-coded, and the refresh cookie was `SameSite=Lax` and only Secure when `DEBUG` was off. `check --deploy` reported W004, W008, W012, W016, W018 and `mail.E001`.
- **Stages 2–6** fixed these one at a time: CORS, security headers and CSP, CSRF protection, HTTPS settings behind one switch, then secrets and production guards.
- **Stage 7** verified the result. A production-like `check --deploy` shows only the expected W005 and W021, and a live server sends all the security headers and the correct CORS answers.

**Files changed:** `backend-service/config/settings.py`, `backend-service/authentication/views.py`, `backend-service/authentication/tests.py` and `web-dashboard/src/services/apiClient.js` (one header).

**New files:** `backend-service/config/test_cors.py`, `test_security_headers.py`, `test_https_settings.py`, `test_secrets_guards.py` and `subprocess_helpers.py`.

**Tests:** all 167 backend tests pass. Nothing was committed, and no `.env` file or key was read or printed.

**What is left:** the remaining work needs the production server. It is listed under "Open items for deployment" at the end.

| SDD security requirement (backend settings) | Source | Stage | Status |
|---|---|---|---|
| HTTP requests redirected to HTTPS | SDD §3.5 "Data in transit"; §3.7 ("serves only HTTPS") | 5 | Needs the production server (the setting and `check --deploy` are tested) |
| HSTS header enabled | SDD §3.5 "Data in transit"; Table 2 | 5 | Needs the production server (the setting and `check --deploy` are tested) |
| Content-Security-Policy header | SDD §3.5 Table 2 (XSS) | 3 | Done and tested (API and admin, live in Stage 7). The built dashboard can only be checked under the CSP once Django serves it (open items). |
| CORS restricted to the dashboard's origin | SDD §3.5 Table 2 (CSRF / unwanted origins) | 2 | Done and tested |
| CSRF protection on cookie-based endpoints | SDD §3.5 Table 2 (CSRF / unwanted origins) | 4 | Done and tested |
| Refresh cookie HttpOnly and SameSite | SDD §3.5 Authentication | 4–5 | Done and tested |
| Refresh cookie Secure | SDD §3.5 Authentication | 5 | Needs the production server (unit-tested with `USE_HTTPS=True`; a browser only keeps Secure cookies over HTTPS) |
| Secrets in environment variables, no default | SDD §3.5 "Key and secret management"; §3.7 Startup | 6 | Done and tested |
| Separate token signing key | SDD §3.5 "Key and secret management" | 6 | Done and tested |
| DEBUG off in production | Not in the SDD (my decision). The startup guard follows SDD §3.7 ("refuses to start"). | 5–6 | Done and tested (guard). The production value needs the production server. |
| ALLOWED_HOSTS lists the real host names | Not in the SDD (my decision) | 6 | Done and tested (guard). The production value needs the production server. |

## Stage 1: Check current state

### `python manage.py check --deploy` (venv active, in `backend-service/`)

| ID | Level | Meaning |
|---|---|---|
| security.W004 | Warning | `SECURE_HSTS_SECONDS` is not set, so there is no HSTS header. |
| security.W008 | Warning | `SECURE_SSL_REDIRECT` is not `True`, so HTTP is not redirected to HTTPS. |
| security.W012 | Warning | `SESSION_COOKIE_SECURE` is not `True`, so the session cookie can be sent over plain HTTP. |
| security.W016 | Warning | `CSRF_COOKIE_SECURE` is not `True`, so the CSRF cookie can be sent over plain HTTP. |
| security.W018 | Warning | `DEBUG` is `True` in the current (local) environment. |
| mail.E001 | Error | The default mailer uses the development-only console email backend (not a security setting). |

The check reported no W009 (weak `SECRET_KEY`) and no W020 (empty `ALLOWED_HOSTS`), so in the current environment both are set.

### Settings table

| Item | Current value | File | SDD requirement (or "not found") |
|---|---|---|---|
| DEBUG | `env.bool("DEBUG", default=False)`; currently `True` in the local env (W018) | `backend-service/config/settings.py:30` | not found |
| ALLOWED_HOSTS | `env.list("ALLOWED_HOSTS", default=[])`; non-empty in the local env (no W020) | `backend-service/config/settings.py:32` | not found |
| SECRET_KEY | From the environment (`env("SECRET_KEY")`, no default), not written in code | `backend-service/config/settings.py:27` | SDD §3.5 "Key and secret management": secret key, token signing key and DB credentials in environment variables, never committed; different dev and prod keys. SDD §3.7: if a required secret is missing, "the backend refuses to start and does not fall back to a default value". |
| CORS | `CORS_ALLOWED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]`; `CorsMiddleware` is first in `MIDDLEWARE`; no `CORS_ALLOW_CREDENTIALS` | `backend-service/config/settings.py:66-69`, `:54` | SDD §3.5 Table 2 (CSRF / unwanted origins): "CORS restricted to the dashboard's origin". |
| CSP | not set (no `SECURE_CSP`, no CSP middleware, no CSP header found in the backend or `web-dashboard`) | — | SDD §3.5 Table 2 (XSS): "React output escaping; refresh token in an HttpOnly cookie; Content-Security-Policy header". |
| SECURE_SSL_REDIRECT | not set (default `False`) | — | SDD §3.5 "Data in transit": "HTTP requests are redirected to HTTPS". SDD §3.7: "The backend serves only HTTPS." |
| SECURE_HSTS_SECONDS | not set (default `0`) | — | SDD §3.5 "Data in transit": "the HSTS header is enabled". SDD §3.5 Table 2: "HTTPS (TLS) with HSTS". |
| SESSION_COOKIE_SECURE | not set (default `False`) | — | not found by name. Related: SDD §3.5 "Data in transit": all client-backend traffic uses HTTPS (TLS). |
| CSRF_COOKIE_SECURE | not set (default `False`) | — | not found by name. Related: SDD §3.5 Table 2: "CSRF protection on cookie-based endpoints"; all traffic over HTTPS. |
| SECURE_CONTENT_TYPE_NOSNIFF | not set in code; Django default `True` applies | — | not found |
| X_FRAME_OPTIONS | not set in code; Django default `"DENY"` applies (`XFrameOptionsMiddleware` is active) | — (middleware at `backend-service/config/settings.py:61`) | not found |
| Security middleware | `CorsMiddleware`, `SecurityMiddleware`, `SessionMiddleware`, `CommonMiddleware`, `CsrfViewMiddleware`, `AuthenticationMiddleware`, `MessageMiddleware`, `XFrameOptionsMiddleware` | `backend-service/config/settings.py:53-62` | not found as a list. Related: SDD §3.5 Table 2 "CSRF protection on cookie-based endpoints". Note: `CsrfViewMiddleware` is present, but DRF `APIView` exempts views from it, and the refresh and logout views (`authentication/views.py:162`, `:266`) use `authentication_classes = []`, so no CSRF token is checked there. |
| Refresh cookie: HttpOnly | `httponly=True` | `backend-service/authentication/views.py:134`, `:239` | SDD §3.5 "Authentication": refresh token "in an HttpOnly, Secure, SameSite cookie, so scripts injected into the page cannot read them". |
| Refresh cookie: Secure | `secure=not settings.DEBUG` (not Secure while `DEBUG=True`) | `backend-service/authentication/views.py:137`, `:242` | SDD §3.5 "Authentication": "Secure" (no exception for development is stated). |
| Refresh cookie: SameSite | `samesite="Lax"` | `backend-service/authentication/views.py:135`, `:240` | SDD §3.5 "Authentication": "SameSite" (no value given). SDD §3.5 Table 2: "SameSite cookies". |
| Refresh cookie: path | `path="/api/auth/"` (and `delete_cookie(..., path="/api/auth/")` on logout) | `backend-service/authentication/views.py:136`, `:241`, `:285` | not found |
| Refresh cookie: max age | `max_age=30 * 60` (1800 s); `REFRESH_TOKEN_LIFETIME = 30 min` with rotation | `backend-service/authentication/views.py:138`, `:243`; `backend-service/config/settings.py:165` | SDD §3.5 "Authentication": "logs the user out after 30 minutes of inactivity". SDD §4 AuthAPI `checkToken`: "A token stops working after 30 minutes without activity." SDD §3.7: on logout or inactivity "the refresh cookie is removed". |

### All security requirements found in the SDD

| # | Requirement | SDD section |
|---|---|---|
| S1 | Backend uses a secure HTTPS web API | §1 Introduction (item 3); §1.2 Design Goals (4) |
| S2 | Each physiotherapist sees only their own patients; passwords hashed; data over HTTPS; logout after 30 minutes of inactivity; data handled per KVKK | §1 Introduction "Design goals" (Legal and Safety); §1.2 (4); §3.3 "Security & Privacy" |
| S3 | Only the API layer is externally reachable; database isolated | §3.3 "Security & Privacy"; §3.4; §3.5 "Data at rest" |
| S4 | Django and packages kept updated; unmaintained libraries avoided; pinned versions | §3.3 "Issues of Software Reuse" |
| S5 | Queries through the Django ORM, not hand-built SQL (SQL injection) | §3.4; §3.5 Table 2 |
| S6 | All access decisions enforced in the backend, never in the clients | §3.5 intro |
| S7 | Roles Patient and Physiotherapist; physiotherapist accounts created in Django admin; access matrix (Table 1) | §3.5 "User Model and Access Matrix" |
| S8 | Session records cannot be edited or deleted by any role | §3.5 "Design decisions behind the matrix" |
| S9 | Passwords not retrievable; patient credentials shown once | §3.5 "Design decisions behind the matrix" |
| S10 | Patient ID taken from the token, never the request body | §3.5 "Design decisions"; Table 2 |
| S11 | Dashboard API rejects patient tokens; session-upload API rejects physiotherapist tokens | §3.5 "Design decisions" |
| S12 | Short-lived access token in the Authorization header, carrying user id and role; plus a refresh token | §3.5 "Authentication" |
| S13 | Dashboard: access token in memory, refresh token in an HttpOnly, Secure, SameSite cookie | §3.5 "Authentication" |
| S14 | Dashboard logout after 30 minutes of inactivity; Unity keeps tokens in memory only | §3.5 "Authentication"; §3.7; §4 AuthAPI `checkToken` |
| S15 | Passwords hashed with Django's hashing (PBKDF2-SHA256 by default) | §3.5 "Password handling" |
| S16 | Patient passwords from a cryptographically secure random generator | §3.5 "Password handling" |
| S17 | Login errors never reveal whether username or password was wrong | §3.5 "Password handling"; Table 2 |
| S18 | Lock after 5 consecutive failed logins for 15 minutes (configurable); rate limit login per IP; atomic failed-login counter | §3.5 "Brute-force protection"; §3.6 table row 9 |
| S19 | Offline pending sessions hold no password or personal details; upload rejected if patient ID does not match the token | §3.5 "Offline behavior" |
| S20 | Two-step authorization: role check, then ownership-filtered queries; foreign records return "not found" | §3.5 "Authorization Enforcement" |
| S21 | All client-backend traffic over HTTPS (TLS); HTTP redirected to HTTPS; HSTS enabled | §3.5 "Data in transit"; Table 2 |
| S22 | Bluetooth link carries no identity or personal data | §3.5 "Data in transit" |
| S23 | DB reachable only from the backend with a restricted account; disk-level encryption by the host; data minimization (KVKK) | §3.5 "Data at rest" |
| S24 | Secrets in environment variables, never committed; separate dev and prod keys; TLS certificate auto-renewed; signing-key rotation procedure | §3.5 "Key and secret management"; Table 2 |
| S25 | XSS: React escaping, HttpOnly refresh cookie, Content-Security-Policy header | §3.5 Table 2 |
| S26 | CSRF / unwanted origins: SameSite cookies, CSRF protection on cookie-based endpoints, CORS restricted to the dashboard's origin | §3.5 Table 2 |
| S27 | Server-side validation of session value ranges | §3.5 Table 2 |
| S28 | Audit log of logins (success and failure), lockouts, registrations and record access, with user id, time and action; never passwords or tokens | §3.5 "Audit logging" |
| S29 | Health data is sensitive under KVKK; no real patient data processed during the project | §3.5 "Privacy and legal scope" |
| S30 | Backend refuses to start if a required secret is missing, with no default fallback; serves only HTTPS | §3.7 "Startup" |
| S31 | Every request except login needs a valid token; backend checks the user may see the data | §4 "Subsystem Services" |

### All security requirements found in the RAD

| # | Requirement | RAD section |
|---|---|---|
| R1 | Generate a username and password for each registered patient | §3.2 Requirements, "User authentication and account management" |
| R2 | Lock an account temporarily after repeated failed login attempts | §3.2 Requirements; §3.2.1 UC-02 ALT 3b |
| R3 | Physiotherapists access only their own patients; patients only their own data | §3.2 Requirements; UC-02 Post Condition |
| R4 | Wrong login shows a general error that does not say which field was wrong | §3.2.1 UC-02 ALT 3a |
| R5 | Logout or idle too long ends the session and returns to the login screen | §3.2.1 UC-02 ALT *a |
| R6 | Game and dashboard talk to the backend through a secure web API over HTTPS | §3.3 Nonfunctional, "External Interface" |
| R7 | Patient data visible only to the assigned physiotherapist; protected by login; passwords hashed; data sent over HTTPS; automatic logout after 30 minutes of inactivity; KVKK | §3.3 Nonfunctional, "Legal"; "Other Constraints" |

The RAD does not mention CSP, HSTS, cookie flags, CORS, `DEBUG`, `ALLOWED_HOSTS` or security headers. Those details appear only in the SDD.

## Stage 2: CORS

### How the frontend calls the backend (read only)

| Finding | Where |
|---|---|
| The base URL is relative (`baseURL: ""`), so every call goes to `/api/...` on the page's own origin. | `web-dashboard/src/services/apiClient.js:43-46` |
| The Vite dev server proxies `/api` to `http://127.0.0.1:8000` on the server side. | `web-dashboard/vite.config.js` |
| `withCredentials: true` is set on the axios instance. | `web-dashboard/src/services/apiClient.js:45` |
| The frontend never reads the refresh cookie. The browser sends it automatically on `POST /api/auth/refresh/` (start-up and after a 401) and `POST /api/auth/logout/`. | `web-dashboard/src/services/apiClient.js:99-100`, `:168`, `:179`; `web-dashboard/src/auth/AuthContext.jsx:50` |

**Conclusion:** the browser only ever sends requests to its own origin (`http://localhost:5173` in development), so CORS does not apply to the dashboard. The refresh cookie works as a same-origin cookie. In production, SDD §3.7 says "the browser loads the dashboard pages from the Backend Service", which is also same-origin (from SDD).

### What changed

**`backend-service/config/settings.py` (CORS block only):**

| Change | Reason | Source |
|---|---|---|
| `CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:5173", "http://127.0.0.1:5173"])` | The allowed origins are restricted to the dashboard and set per environment, so production can name its real origin without a code change. The default keeps local work unchanged. | Restriction to the dashboard's origin: from SDD (§3.5 Table 2, "CORS restricted to the dashboard's origin"). Reading it from an env var: from SDD (§3.5 "Key and secret management" and §3.7 put backend settings in environment variables) and my decision. The default values: my decision, keeping the previous values. |
| `CORS_ALLOW_ALL_ORIGINS = False` | Sets explicitly that every origin is never allowed. This is the library default, but writing it down makes the intent clear. A `*` in `CORS_ALLOWED_ORIGINS` is also rejected by django-cors-headers' own system check, because every origin must include a scheme. | From SDD (§3.5 Table 2) and my decision (writing it explicitly). |
| `CORS_URLS_REGEX = r"^/api/.*$"` | CORS headers are only added to API paths, not to `/admin/` or anything else. | My decision (including the exact pattern). |
| `CORS_ALLOW_CREDENTIALS` **not** added | The dashboard calls the API from the same origin, so the cookie is sent without CORS credentials. Enabling it would let every allowed origin make cookie-carrying cross-origin requests to `/api/auth/refresh/` and `/api/auth/logout/`, which widens exposure for no benefit. It is only needed if the dashboard is ever hosted on a different origin from the API. | My decision, based on the frontend findings above and SDD §3.7 (dashboard served by the Backend Service). |

**`backend-service/config/test_cors.py` (new file, 6 tests, no database):**

The allowed origins are pinned with `override_settings`, so the results do not depend on `.env` (my decision).

| Test | Checks |
|---|---|
| `test_allowed_origin_gets_allow_origin_header` | `http://localhost:5173` gets `Access-Control-Allow-Origin: http://localhost:5173` on `/api/auth/login/`. |
| `test_unknown_origin_gets_no_allow_origin_header` | `http://evil.example` gets no `Access-Control-Allow-Origin`. |
| `test_preflight_from_allowed_origin` | `OPTIONS` with `Access-Control-Request-Method: POST` returns 200, echoes the origin and lists `POST` in `Access-Control-Allow-Methods`. |
| `test_preflight_from_unknown_origin_is_not_allowed` | The same preflight from an unknown origin gets no `Access-Control-Allow-Origin`. |
| `test_non_api_path_gets_no_cors_headers` | A path outside `/api/` gets no CORS header, even from the allowed origin (`CORS_URLS_REGEX`). |
| `test_allow_all_origins_and_credentials_are_off` | `CORS_ALLOW_ALL_ORIGINS` is `False` and `CORS_ALLOW_CREDENTIALS` is not enabled. |

### Test result

`python manage.py test` (venv active, in `backend-service/`):

```
Found 144 test(s).
System check identified no issues (0 silenced).
Ran 144 tests in 167.394s

OK
```

### New environment variable (add to `.env` yourself)

| Name | Format | Example | If not set |
|---|---|---|---|
| `CORS_ALLOWED_ORIGINS` | Comma-separated list of full origins: scheme + host (+ port), no path, no trailing slash, never `*` | `CORS_ALLOWED_ORIGINS=https://dashboard.example.com` | `http://localhost:5173,http://127.0.0.1:5173` |

Local development needs no `.env` change. For production, set it to the real dashboard origin only. If the dashboard is served by the backend itself (SDD §3.7), the browser makes no cross-origin calls, and the list only matters for any future cross-origin client.

## Stage 3: Security headers and CSP

### CSP support in the installed Django 6.1.3 (read in `backend-service/venv`)

| Piece | What it does | File |
|---|---|---|
| `ContentSecurityPolicyMiddleware` | Builds the `Content-Security-Policy` header from `settings.SECURE_CSP` (and `Content-Security-Policy-Report-Only` from `SECURE_CSP_REPORT_ONLY`). An empty config sends no header. It never overwrites a header a view has already set. | `django/middleware/csp.py` |
| `SECURE_CSP`, `SECURE_CSP_REPORT_ONLY` | Both default to `{}`, so there is no CSP until configured. | `django/conf/global_settings.py:681-682` |
| `CSP` enum, `build_policy()` | Constants (`CSP.SELF` = `'self'`, `CSP.NONE` = `'none'`, `CSP.NONCE`, `CSP.UNSAFE_INLINE`, …). `build_policy` joins the directives in order with `; `. | `django/utils/csp.py` |
| `csp_override`, `csp_report_only_override` | Per-view decorators that replace the policy for one view. | `django/views/decorators/csp.py` |
| Nonce support | `LazyNonce` per request; reaches templates only with `django.template.context_processors.csp` (system check `security.W027`). | `django/utils/csp.py`, `django/core/checks/security/base.py` |

No package was installed. The built-in middleware is used (my decision).

### Does the policy fit the dashboard and the admin?

**Built React dashboard (`web-dashboard/dist`; React 19.3.1, Vite 8.3.7, Recharts 3)**
- **Scripts and styles:** `dist/index.html` has one external module script and one external stylesheet, with no inline `<script>` or `<style>`.
- **Style props:** the components use `style={{...}}` props (`ProtectedRoute.jsx`, `LoginPage.jsx`), and Recharts sets SVG styles the same way. React applies them through the DOM style API (`el.style.x = …`), which CSP does not block. CSP only blocks `style="…"` in markup or set with `setAttribute`.
- **React's `createElement("style")`:** the one in the bundle is React DOM's support for hoisted `<style precedence>` elements. The app never renders one.
- **No eval:** no `eval` or `new Function` in the bundles, so `'unsafe-eval'` is not needed.
- **Result:** `style-src 'self'` is enough, and `'unsafe-inline'` was **not** added.
- **Development:** Vite serves the pages, so this CSP only reaches `/api` JSON responses through the proxy. Vite's own dev scripts are not affected.

**Django admin**
- **Scripts:** all admin `<script>` tags load from `src` (static files on `'self'`). The ones with an `id` only carry `data-` attributes.
- **Style attributes:** there are no `style="…"` attributes in the admin templates.
- **The one inline `<style>`:** it is in `admin/change_list.html` (with a nonce attribute) and is only rendered when a ModelAdmin turns off both `actions_on_top` and `actions_on_bottom`. None of ours do (`data_access/admin.py` uses the defaults).
- **Icons:** the admin's SVG icons are same-origin files.
- **Result:** the strict policy does not break the admin, and **no admin override was added**. If a future ModelAdmin turns off both action bars, that one small width rule on the change list would be blocked (cosmetic only).

### What changed in `backend-service/config/settings.py`

| Change | Reason | Label |
|---|---|---|
| A Content-Security-Policy header | XSS countermeasure | from SDD §3.5 (Table 2, "Cross-site scripting (XSS)": "Content-Security-Policy header") |
| The policy must also fit the dashboard pages | The backend serves the dashboard | from SDD §3.7 ("the browser loads the dashboard pages from the Backend Service") |
| `from django.utils.csp import CSP` and `"django.middleware.csp.ContentSecurityPolicyMiddleware"` right after `SecurityMiddleware` | Built-in Django support, no new package | my decision |
| `SECURE_CSP` with: `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'` | Only same-origin resources. `data:` images only (small inline icons). No plugins. No `<base>` hijacking. Forms post only to the same origin. The site cannot be framed. No directive was changed: the check above found no real problem with any of them. | my decision (the SDD names the header, not the directives) |
| `SECURE_CONTENT_TYPE_NOSNIFF = True` | Stops the browser from guessing content types (Django default, now explicit) | my decision |
| `X_FRAME_OPTIONS = "DENY"` | Blocks framing in browsers that ignore `frame-ancestors` (Django default, now explicit) | my decision |
| `SECURE_REFERRER_POLICY = "same-origin"` | Full URLs (which contain patient ids) are not sent as the referrer to other sites | my decision |

### Tests

New file `backend-service/config/test_security_headers.py` (`SimpleTestCase`, no database):

| Test | Checks |
|---|---|
| `test_api_response_has_security_headers` | `GET /api/auth/login/` has the exact CSP string above, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` and `Referrer-Policy: same-origin`. |
| `test_admin_login_page_still_works` | `GET /admin/login/` returns 200 and carries the same CSP header. |
| `test_admin_login_page_has_no_inline_scripts` | Every `<script>` on the admin login page has a `src`. |

Results (venv active, in `backend-service/`):

```
python manage.py test config.test_security_headers
Ran 3 tests in 0.408s
OK

python manage.py test
Found 147 test(s).
System check identified no issues (0 silenced).
Ran 147 tests in 261.410s
OK
```

No new environment variable is needed.

### To check in the browser

- **Admin:** open `http://127.0.0.1:8000/admin/`, log in, then open a change list and a change form (for example Patients). Check that the pages look normal, the sidebar toggles and the dark-mode switch work, and the DevTools Console shows no "Content-Security-Policy" errors.
- **Headers:** in DevTools → Network, click any `/api/…` request and check that the response headers include `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` and `Referrer-Policy: same-origin`.
- **Built dashboard:** this can only be tested once Django serves `web-dashboard/dist` (SDD §3.7), because pages served by Vite (`npm run dev` or `npm run preview`) do not get Django's CSP header. At that point: log in, open the Patient List, add a patient, and open a Patient Overview with charts. Watch the Console for "Content-Security-Policy" errors.

## Stage 4: CSRF protection

### Problem found in Stage 1

`RefreshTokenView` and `LogoutView` (`backend-service/authentication/views.py`) read the refresh-token cookie, but they use `authentication_classes = []`. DRF only enforces Django's CSRF check through `SessionAuthentication`, so these two endpoints had no CSRF check, and only `SameSite=Lax` protected them. SDD §3.5 Table 2 (CSRF / unwanted origins) requires "CSRF protection on cookie-based endpoints".

A second, related gap: before this stage, a physiotherapist refresh token was also accepted in the JSON body. A cross-site form, sent from a browser with no cookie, could post an attacker's physiotherapist token. The refresh response would then set that token as the victim's cookie ("login CSRF": the victim is quietly logged in as the attacker).

### Design

**Rule 1: custom header on cookie requests**
- If a request to `/api/auth/refresh/` or `/api/auth/logout/` carries a **non-empty** refresh cookie (`refresh_token`, or the legacy `refresh`), it must also send `X-Requested-With: XMLHttpRequest`.
- Otherwise the answer is `403 {"detail": "CSRF check failed."}`, and nothing happens: no rotation, no blacklisting, and the cookie is not cleared.
- **Why it works:** a cross-site HTML form cannot add custom headers. A cross-site `fetch` that adds one triggers a CORS preflight, which our CORS (Stage 2) rejects for unknown origins, and credentials are not allowed for any origin.
- **Requests without a cookie** (the Unity game, body only) are not affected.
- **Only a non-empty cookie counts:** a deleted cookie (`refresh_token=""`) carries no token, so it cannot be used to act on anything. This came up in the tests: Django's test client keeps a deleted cookie as an empty value, where a browser would drop it.

**Rule 2: physiotherapist refresh only from the cookie**
- In `RefreshTokenView`, a valid token with `role == "physiotherapist"` that did not come from the cookie is refused with `401 {"detail": "Invalid or expired token."}`. This is the same message as for a bad token, so the response does not reveal that the token itself was valid.
- Patients keep using the body.
- Before this change, `scripts/` and `docs/` were searched. No script or test refreshes or logs out a physiotherapist through the body. The 4 scripts in `scripts/` never call `/api/auth/refresh/` or `/api/auth/logout/`. `docs/REPORT_authapi.md` §2 already documents cookie for the physiotherapist and body for the patient.

**Why no Origin check**
- The Vite dev proxy uses `changeOrigin: true`, so Django sees `Host: 127.0.0.1:8000` while the browser sends `Origin: http://localhost:5173`. A same-origin Origin-vs-Host check would reject the real dashboard in development.
- Keeping a separate list of trusted origins in sync adds configuration for little gain over the header.
- For the same reason, Django's token-based CSRF (`csrftoken` cookie plus `X-CSRFToken`) was not used. It also compares Origin/Referer with the Host over HTTPS, and it would need an extra request to fetch the token.

### What changed

| File | Change |
|---|---|
| `backend-service/authentication/views.py` | New constants `CSRF_HEADER = "HTTP_X_REQUESTED_WITH"` and `CSRF_HEADER_VALUE = "XMLHttpRequest"`. New helper `_cookie_csrf_rejected(request)`, called first in `RefreshTokenView.post` and `LogoutView.post`. `RefreshTokenView` now records whether the token came from the cookie (`token_from_cookie`) and refuses physiotherapist tokens that did not. |
| `web-dashboard/src/services/apiClient.js` | One line: `headers: { "X-Requested-With": "XMLHttpRequest" }` on the shared axios instance (plus a comment). Every dashboard request now sends the header. `npm run build` passes (706 modules, built in 1.17 s). |
| `backend-service/authentication/tests.py` | `test_refresh_from_cookie_for_physiotherapist` now sends the header. 7 new tests (below). |

### Labels

| Choice | Label |
|---|---|
| Cookie-based refresh and logout need CSRF protection | from SDD §3.5 (Table 2, "CSRF protection on cookie-based endpoints") |
| The physiotherapist's refresh token belongs only in the HttpOnly cookie, so it is refused from the body | from SDD §3.5 Authentication ("In the dashboard, the access token is kept in memory and the refresh token in an HttpOnly, Secure, SameSite cookie") |
| Patients (Unity) keep the token in the body, unaffected | from SDD §3.5 Authentication ("The Unity application keeps its tokens in memory only"). The body delivery itself was my decision in an earlier stage (`REPORT_authapi.md`). |
| Custom header `X-Requested-With: XMLHttpRequest` as the CSRF mechanism | my decision |
| Header required only when a non-empty refresh cookie is present | my decision |
| `403 {"detail": "CSRF check failed."}` for a missing header | my decision |
| `401 {"detail": "Invalid or expired token."}` for a physiotherapist body token | my decision |
| No Origin check and no Django `csrftoken` | my decision (reasons above) |
| Header set once on the axios instance | my decision |

### Tests

New tests in `backend-service/authentication/tests.py`:

| Test | Checks |
|---|---|
| `test_cookie_refresh_without_csrf_header_returns_403` | 403 and the generic message. No new cookie, and the old cookie is unchanged. The same token then works with the header. |
| `test_cookie_logout_without_csrf_header_returns_403` | 403. The cookie is not cleared, and the token is not blacklisted (a later refresh with the header gives 200). |
| `test_cookie_logout_with_csrf_header_blacklists_and_clears_cookie` | 204. The cookie is cleared, and the old token sent again as the cookie gives 401. |
| `test_body_refresh_and_logout_work_without_csrf_header` | Patient body refresh gives 200 and body logout gives 204, both without the header. |
| `test_login_unaffected_by_csrf_header_rule` | Login without the header gives 200, even with a refresh cookie already present. |
| `test_physiotherapist_body_refresh_is_refused` | A physiotherapist token in the body with no cookie gives 401 `Invalid or expired token.` and no `Set-Cookie`. |
| `test_patient_body_refresh_still_works` | A patient token in the body gives 200 with `access`, `refresh` and `role: patient`. |

Results (venv active, in `backend-service/`):

```
python manage.py test authentication
Ran 31 tests in 42.717s
OK

python manage.py test
Found 154 test(s).
System check identified no issues (0 silenced).
Ran 154 tests in 213.360s
OK
```

The first run of the authentication tests failed one existing test (403 instead of 401), because a deleted, empty cookie was counted as present. This was fixed by counting only a non-empty refresh cookie (Rule 1). The results above are after that fix.

No new environment variable is needed.

### To check in the browser

Restart `npm run dev` so the dashboard uses the new `apiClient.js`.

- **Log in:** in DevTools → Network, the `login/` request has the request header `X-Requested-With: XMLHttpRequest`, and the response sets the `refresh_token` cookie.
- **Reload the page:** you stay logged in and land on the Patient List. The `refresh/` request returns 200 (not 403) and sends the header.
- **Log out:** `logout/` returns 204, and the `refresh_token` cookie is removed (DevTools → Application → Cookies). Reloading now shows the Login page.

## Stage 5: HTTPS settings

### Starting point

- `settings.py` had none of `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `SESSION_COOKIE_SECURE` or `CSRF_COOKIE_SECURE` (Stage 1: W004, W008, W012, W016).
- The refresh cookie was set in two places (login and refresh) with `samesite="Lax"` and `secure=not settings.DEBUG`.
- django-environ's `read_env()` (installed version) uses `os.environ.setdefault` unless `overwrite=True`, which is not passed. So **real process environment variables win over `.env`**. The subprocess tests rely on this.

### What changed

**`backend-service/config/settings.py`** (new block right after `ALLOWED_HOSTS`, plus `from django.core.exceptions import ImproperlyConfigured`):

| Setting | Value | Label |
|---|---|---|
| `USE_HTTPS` | `env.bool("USE_HTTPS", default=False)`: one switch, off locally, on in production | my decision (one switch); the need for HTTPS is from SDD §3.5 "Data in transit" and SDD §3.7 ("The backend serves only HTTPS") |
| Startup guard | `if not DEBUG and not USE_HTTPS: raise ImproperlyConfigured(...)` | the rule that the backend refuses to start on a wrong configuration is from SDD §3.7 ("the backend refuses to start and does not fall back to a default value", said there for missing secrets). Applying it to DEBUG/USE_HTTPS and choosing a startup error over a deploy-only system check is my decision (approved). |
| `SECURE_SSL_REDIRECT` | `USE_HTTPS` | from SDD §3.5 "Data in transit" ("HTTP requests are redirected to HTTPS") |
| `SECURE_HSTS_SECONDS` | `env.int("HSTS_SECONDS", default=3600)` when `USE_HTTPS`, else `0` | HSTS: from SDD §3.5 "Data in transit" ("the HSTS header is enabled"). The 3600 s starting value is my decision. Forcing `0` when HTTPS is off is my decision, so a browser is never pinned to HTTPS for `localhost` even if `HSTS_SECONDS` is in `.env`. |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS` | `False` | my decision (we do not control every subdomain of the production host) |
| `SECURE_HSTS_PRELOAD` | `False` | my decision (preload is hard to undo) |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | `USE_HTTPS` | my decision (the SDD does not name them; they follow from SDD §3.5 "all communication … uses HTTPS (TLS)") |
| `SECURE_PROXY_SSL_HEADER` | `("HTTP_X_FORWARDED_PROTO", "https")` only when `TRUST_PROXY_HTTPS=True` | my decision. The comment in `settings.py` explains that it must only be on behind a reverse proxy that terminates TLS and always overwrites `X-Forwarded-Proto`. If it is off behind such a proxy, Django sees every request as http and the SSL redirect loops. If it is on with no proxy, any client can send the header and make plain http look like https. |

**`backend-service/authentication/views.py`:**

| Change | Label |
|---|---|
| A new helper, `_set_refresh_cookie(response, value)`, holds all cookie flags in one place. Login and refresh both call it. A new constant `REFRESH_COOKIE_PATH = "/api/auth/"`. | my decision |
| `httponly=True`, `secure=settings.USE_HTTPS`, SameSite set | from SDD §3.5 Authentication ("HttpOnly, Secure, SameSite cookie") |
| `Secure` follows `USE_HTTPS` (no longer `not DEBUG`) | my decision |
| `samesite="Strict"` (was `Lax`) | my decision, based on SDD §3.7 (the dashboard pages come from the backend) |
| Logout's `delete_cookie` calls now pass the same path constant and `samesite="Strict"` | my decision (the clearing header matches the cookie it clears) |

### Why SameSite=Strict, and what would break

- **When a cookie is sent:** a browser sends a `Strict` cookie only on requests that are *same-site* with the page that started them.
- **When the dashboard sends it:** the refresh cookie has path `/api/auth/`. Only the dashboard page's own `fetch` to `/api/auth/refresh/` and `/api/auth/logout/` sends it.
- **Same-site in both setups:** the page and the API are the same site in development (the Vite proxy serves both from `localhost:5173`) and in production (the backend serves the dashboard, SDD §3.7). So `Strict` still reaches those requests.
- **Opening a link from elsewhere:** a link from an email or another site to the dashboard still works. The page load itself does not need the cookie, and the refresh `fetch` that follows is started by the dashboard page, so it is same-site. "Reload and stay logged in" is unchanged.
- **What Strict adds over Lax:** a top-level cross-site navigation straight to `/api/auth/...` no longer carries the cookie.
- **What would break:** if the dashboard and the API were ever on *different sites* (a different registrable domain, or `http` vs `https`), the dashboard's `fetch` would not carry the cookie under `Strict` *or* `Lax`. Login would appear to work, but reload and refresh would return 401 and log the user out. That setup would need `SameSite=None; Secure` and `CORS_ALLOW_CREDENTIALS = True`, which Stage 2 deliberately does not enable. Different subdomains of the same registrable domain (for example `app.example.com` and `api.example.com`) still count as the same site.

### New environment variables (add to `.env` yourself)

| Name | Meaning | Default (if not set) | Example for production |
|---|---|---|---|
| `USE_HTTPS` | One switch for HTTPS: SSL redirect, HSTS, Secure session/CSRF/refresh cookies. Must be `True` whenever `DEBUG` is off, or the backend refuses to start. | `False` | `USE_HTTPS=True` |
| `HSTS_SECONDS` | HSTS `max-age` in seconds. Only used when `USE_HTTPS=True`. Raise it once HTTPS is verified. | `3600` | `HSTS_SECONDS=3600` (later, for example, `31536000`) |
| `TRUST_PROXY_HTTPS` | Trust `X-Forwarded-Proto: https` from a reverse proxy that terminates TLS. Only behind such a proxy. | `False` | `TRUST_PROXY_HTTPS=True` (only if the host puts a TLS proxy in front of Django) |

Local development needs no change: leave all three unset and keep `DEBUG=True`.

### Unity game

Once the production server has HTTPS, **the Unity game must use an `https://` address for the backend.**
- With `SECURE_SSL_REDIRECT` on, an `http://` request gets a 301 redirect.
- Many HTTP clients turn a redirected `POST` into a `GET` and drop the body, so login and session upload would fail.
- Even where the redirect is followed correctly, the password and tokens would first travel over plain http.

### Tests

**New file `backend-service/config/test_https_settings.py` (no database):**

| Test | Checks |
|---|---|
| `test_deploy_check_clears_https_warnings_when_use_https_on` | Subprocess `manage.py check --deploy` with `USE_HTTPS=True` and `DEBUG=False` in its environment: W004, W008, W012, W016 and W018 are absent. |
| `test_startup_refused_when_debug_off_and_https_off` | Subprocess `manage.py check` with `DEBUG=False` and `USE_HTTPS=False`: non-zero exit, `ImproperlyConfigured` mentioning `USE_HTTPS`. |
| `test_local_development_still_starts` | Subprocess `manage.py check` with `DEBUG=True` and `USE_HTTPS=False`: exit 0, no guard error. |
| `test_cookie_secure_and_strict_when_https_on` | With `USE_HTTPS=True`: the refresh cookie is Secure, SameSite=Strict, HttpOnly, path `/api/auth/`, max-age 1800. |
| `test_cookie_not_secure_when_https_off` | With `USE_HTTPS=False`: the refresh cookie is not Secure, and is still Strict and HttpOnly. |

**Updated:** `authentication/tests.py` `test_login_success_physiotherapist` now expects `samesite == "Strict"`.

**`check --deploy` with `USE_HTTPS=True DEBUG=False`** (IDs only): `mail.E001`, `security.W005`, `security.W021`.
- W005 (no `includeSubDomains`) and W021 (no `preload`) are expected, from the decisions above.
- `mail.E001` (console email backend) is unrelated to HTTPS and still open.

Results (venv active, in `backend-service/`):

```
python manage.py test config.test_https_settings authentication
Ran 36 tests in 34.874s
OK

python manage.py test
Found 159 test(s).
System check identified no issues (0 silenced).
Ran 159 tests in 152.276s
OK
```

### To check in the browser

Restart `python manage.py runserver` so the new settings load. With your local `.env` (`DEBUG=True`, `USE_HTTPS` unset):

- **Login cookie:** log in to the dashboard. In DevTools → Application → Cookies, `refresh_token` shows **SameSite: Strict**, HttpOnly ✓, and Secure empty (expected on http).
- **Reload:** reload the page and you stay logged in. `refresh/` returns 200.
- **Link from elsewhere:** open the dashboard from a link on another page (for example, paste the URL into a different site's page and click it). After the page loads, you are still logged in.
- **Logout:** log out, and the cookie is removed.
- **No redirect locally:** `http://127.0.0.1:8000/admin/` still opens over http, with no redirect and no `Strict-Transport-Security` header in the response.
- **Production (later, over HTTPS):** check that `http://` redirects to `https://`, the response has `Strict-Transport-Security: max-age=3600`, and the `refresh_token`, `sessionid` and `csrftoken` cookies show Secure ✓.

## Stage 6: Secrets and production guards

### Starting point (read only)

- `SECRET_KEY` and `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` already used `env()` with no default, so a missing value already stopped the backend.
- `SIMPLE_JWT` had no `SIGNING_KEY`. simplejwt then signs with `settings.SECRET_KEY` (`rest_framework_simplejwt/settings.py:20`), so the two keys SDD §3.5 names were in fact one.
- **Where tokens are created and verified:** `RefreshToken()` in login (`authentication/views.py`), `RefreshToken(raw)` in refresh and logout, and `AccessToken(raw)` in `authentication/authentication.py`. The tests in `authentication`, `patients` and `sessionapi` build tokens with the same simplejwt classes. Nothing calls `jwt.encode`/`jwt.decode` directly. So setting `SIMPLE_JWT["SIGNING_KEY"]` moves **every** place, the tests included, to the new key, and no test or helper needed a code change for the key itself.

### What changed

**`backend-service/config/settings.py`:**

| Change | Label |
|---|---|
| `JWT_SIGNING_KEY = env("JWT_SIGNING_KEY")` with no default. If it is missing, django-environ raises `ImproperlyConfigured` and the backend does not start. | Separate token signing key in an environment variable: from SDD §3.5 "Key and secret management". No default and refuse to start: from SDD §3.7 Startup. |
| An empty `JWT_SIGNING_KEY=` is also refused (`"JWT_SIGNING_KEY is empty."`), in every mode | my decision (otherwise an empty key would be accepted silently) |
| `SIMPLE_JWT["SIGNING_KEY"] = JWT_SIGNING_KEY` | from SDD §3.5 "Key and secret management" |
| Production guard, DEBUG off only: `ALLOWED_HOSTS` empty or containing `"*"` → `ImproperlyConfigured` | my decision. The SDD does not name `ALLOWED_HOSTS`. An empty list rejects every request, and `*` accepts any Host header (Host header attacks). |
| Production guard, DEBUG off only: `SECRET_KEY` starting with `django-insecure-` → `ImproperlyConfigured` | Different keys for development and production: from SDD §3.5 "Key and secret management" ("Development and production use different keys"). Using the startproject prefix as the test is my decision. |
| Production guard, DEBUG off only: `JWT_SIGNING_KEY == SECRET_KEY` → `ImproperlyConfigured` | Two separate keys: from SDD §3.5 "Key and secret management". Making it a startup error is my decision. |
| All guard messages name the problem and never print a secret value | my decision |
| `SILENCED_SYSTEM_CHECKS = ["mail.E001"]`, with a comment that the system sends no email and the line should be removed if email is added | my decision (approved, see below) |

All guards run only when `DEBUG` is off, so local runs with `DEBUG=True` are unaffected. The empty-`JWT_SIGNING_KEY` check is the only one that applies in every mode. The Stage 5 HTTPS guard (`DEBUG` off requires `USE_HTTPS=True`) is unchanged.

**`mail.E001` (how the installed Django decides, `django/core/checks/mail.py`)**
- It is a `deploy=True` check, so it only runs with `check --deploy`.
- It errors when `MAILERS["default"]["BACKEND"]` is in `NON_PRODUCTION_EMAIL_BACKENDS`: console, **dummy**, filebased or locmem. Switching to the dummy backend would therefore *not* clear it.
- This system sends no email: no `send_mail`, `EmailMessage` or `mail_admins` in our code, and Django's default `mail_admins` log handler sends nothing, because `ADMINS = []`.
- The honest fix is to silence exactly this one check with a written reason, and to keep the console backend. Removing `MAILERS` was the alternative. It would make Django fall back to its SMTP default without saying why anywhere.

**Tests:**

| File | Change |
|---|---|
| `backend-service/config/subprocess_helpers.py` (new, not a test module) | `run_manage()` (moved from `test_https_settings.py`) and `production_env()`, a valid production configuration with **fresh random** `SECRET_KEY` and `JWT_SIGNING_KEY`, `ALLOWED_HOSTS=testserver`, `DEBUG=False` and `USE_HTTPS=True`. Process variables win over `.env` (django-environ `setdefault`), so the tests neither depend on nor reveal the keys in `.env`. |
| `backend-service/config/test_https_settings.py` | Uses the shared helper. Its `DEBUG=False` runs now pass `production_env()`, so they also pass the new guards whatever key is in your local `.env`. |
| `backend-service/config/test_secrets_guards.py` (new) | 8 tests, below. |

| Test | Checks |
|---|---|
| `test_valid_production_configuration_starts` | `check --deploy` with a valid production configuration: exit 0, no guard error, no `mail.E001`. |
| `test_refused_when_allowed_hosts_empty` | Empty `ALLOWED_HOSTS` → refuses to start. |
| `test_refused_when_allowed_hosts_contains_star` | `ALLOWED_HOSTS=example.com,*` → refuses to start. |
| `test_refused_when_secret_key_is_insecure_dev_key` | `django-insecure-…` key → refuses to start. |
| `test_refused_when_jwt_key_equals_secret_key` | Equal keys → refuses to start. |
| `test_refused_without_jwt_signing_key` | Empty `JWT_SIGNING_KEY` → refuses to start, in production **and** with `DEBUG=True`. |
| `test_debug_on_skips_production_guards` | `DEBUG=True` with empty `ALLOWED_HOSTS` and a `django-insecure-` key → still starts. |
| `test_tokens_signed_with_jwt_signing_key_not_secret_key` | A new `AccessToken` verifies with `JWT_SIGNING_KEY` and fails (`InvalidSignatureError`) with `SECRET_KEY`. In the local environment the two keys differ, so this negative check did run. Only a true/false was printed. |

**Limit of the tests:** a completely *absent* `JWT_SIGNING_KEY` cannot be tested by subprocess, because `.env` would supply it (process variables only win when set), and `.env` must not be edited. That path is django-environ's own "missing variable" error, the same one that already protects `SECRET_KEY` and the `DB_*` values. The empty-value test covers our own check.

### Rotating the token signing key

Changing `JWT_SIGNING_KEY` makes every existing access and refresh token invalid, so **every user is logged out at once** and must log in again: physiotherapists on the dashboard, and patients in the Unity game. This is the SDD's rotation procedure if a key is suspected to be exposed (SDD §3.5 "Key and secret management": "Rotating the token signing key immediately invalidates all active tokens and forces every user to log in again"). Changing `SECRET_KEY` no longer affects tokens. It still invalidates Django admin sessions.

### Environment variables needed in production

All of these are generated or chosen by the person deploying the backend (the dev team), stored only in the environment on the deployment host, and **never committed**. `.env` must stay out of git.

| Name | Meaning | Who generates it | Never committed |
|---|---|---|---|
| `SECRET_KEY` | Django secret key (sessions, CSRF, signing in Django). Must not start with `django-insecure-`. | Dev team, for example `python -c "import secrets; print(secrets.token_urlsafe(50))"`, a new value for production | Yes |
| `JWT_SIGNING_KEY` | Signs and verifies all access and refresh tokens. Must differ from `SECRET_KEY`. Rotating it logs everybody out. | Dev team, generated the same way, separately from `SECRET_KEY` | Yes |
| `DEBUG` | Must be `False` in production | Dev team | Yes (in `.env` / host config) |
| `ALLOWED_HOSTS` | Comma-separated real host names of the backend. Not empty, no `*`. | Dev team, from the hosting platform's domain | Yes |
| `USE_HTTPS` | Must be `True` when `DEBUG` is off (Stage 5) | Dev team | Yes |
| `HSTS_SECONDS` | HSTS max-age (optional, default 3600) (Stage 5) | Dev team | Yes |
| `TRUST_PROXY_HTTPS` | `True` only behind a TLS-terminating proxy (optional, Stage 5) | Dev team | Yes |
| `CORS_ALLOWED_ORIGINS` | Dashboard origin(s), optional (Stage 2) | Dev team | Yes |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Database connection for the restricted backend account (SDD §3.5 "Data at rest") | Dev team / database administrator on the host | Yes |

### Test results

Venv active, in `backend-service/`:

```
python manage.py test config.test_secrets_guards config.test_https_settings authentication
Ran 44 tests in 39.169s
OK

python manage.py test
Found 167 test(s).
System check identified no issues (0 silenced).
Ran 167 tests in 156.530s
OK
```

`python manage.py check --deploy` with a valid production configuration (`test_valid_production_configuration_starts`) now exits 0. `mail.E001` is gone, and the only remaining output is the expected W005 and W021 from Stage 5.

## Stage 7: Final check

### Production-like `check --deploy`

`python manage.py check --deploy` was run in a subprocess with `production_env()` from `backend-service/config/subprocess_helpers.py`: `DEBUG=False`, `USE_HTTPS=True`, `ALLOWED_HOSTS=testserver`, and fresh random `SECRET_KEY` and `JWT_SIGNING_KEY`. The keys were never printed.

Result: exit code 0, `System check identified 2 issues (1 silenced).`

| ID | Meaning |
|---|---|
| security.W005 | HSTS is on, but `SECURE_HSTS_INCLUDE_SUBDOMAINS` is not `True`. This is deliberate (Stage 5): we do not control every subdomain of the production host. |
| security.W021 | HSTS is on, but `SECURE_HSTS_PRELOAD` is not `True`. This is deliberate (Stage 5): preload is hard to undo. |
| (silenced) mail.E001 | Development-only email backend. Silenced on purpose because the system sends no email (Stage 6). |

The Stage 1 warnings W004, W008, W012, W016 and W018 are gone.

### Live headers

A temporary dev server was started on `127.0.0.1:8001` (`runserver --noreload`) with the normal local settings and queried with `curl`. Only the requested headers are shown.

| Request | Status | Content-Security-Policy | X-Content-Type-Options | X-Frame-Options | Referrer-Policy |
|---|---|---|---|---|---|
| `GET /api/auth/login/` | 405 | `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'` | `nosniff` | `DENY` | `same-origin` |
| `GET /admin/login/` | 200 | same policy as above | `nosniff` | `DENY` | `same-origin` |

| Request | Access-Control-Allow-Origin |
|---|---|
| `GET /api/auth/login/` with `Origin: http://localhost:5173` | `http://localhost:5173` |
| `GET /api/auth/login/` with `Origin: http://evil.example` | absent |

The server was then stopped, and port 8001 had no listener afterwards. The developer's own server on port 8000 was not touched.

### Repository state

`git status --short` (nothing staged or committed):

- Modified: `backend-service/authentication/tests.py`, `backend-service/authentication/views.py`, `backend-service/config/settings.py`, `web-dashboard/src/services/apiClient.js`.
- Untracked: `backend-service/config/subprocess_helpers.py`, `backend-service/config/test_cors.py`, `backend-service/config/test_https_settings.py`, `backend-service/config/test_secrets_guards.py`, `backend-service/config/test_security_headers.py`, `docs/REPORT_security_settings.md`, `docs/RAD.pdf`, `docs/SDD_21SOFT1085_22COMP1048_21COMP1073.pdf`.
- `.env`, `audit.log`, `db.sqlite3`, `venv`, `node_modules` and `dist` do **not** appear.

## Open items for deployment

This list is my decision. Each item can only be done or fully proven on the production server.

1. **Serve the dashboard from the backend** (SDD §3.7, "the browser loads the dashboard pages from the Backend Service"). Serve `web-dashboard/dist` from Django, including the Django admin static files (`collectstatic`). This keeps the dashboard and the API on the same site, which the CORS (Stage 2), CSRF (Stage 4) and SameSite=Strict (Stage 5) choices rely on.
2. **Production environment variables** (Stages 2, 5 and 6), never committed:
   - A new `SECRET_KEY` and a new, different `JWT_SIGNING_KEY` (not the development keys).
   - `ALLOWED_HOSTS` with the real host names.
   - `USE_HTTPS=True`.
   - `HSTS_SECONDS`: start at 3600 and raise it (for example to 31536000) only after HTTPS is verified.
   - `TRUST_PROXY_HTTPS=True` only behind a TLS-terminating proxy that sets `X-Forwarded-Proto`.
   - `CORS_ALLOWED_ORIGINS` with the dashboard origin.
3. **Database** reachable only from the backend, with its own restricted account (SDD §3.5 "Data at rest").
4. **TLS certificate** issued and renewed automatically by the hosting platform or a certificate authority such as Let's Encrypt (SDD §3.5 "Key and secret management").
5. **Test the built dashboard against the CSP in a browser** once Django serves it: log in, open the Patient List, add a patient, and open a Patient Overview with charts. There should be no "Content-Security-Policy" errors in the Console (Stage 3).
6. **Unity game:** use the `https://` backend address, and set "Allow downloads over HTTP" back to **Not allowed** (Stage 5).
7. **Remove the Radmin test network and its firewall rule.**
8. **Change the throwaway admin password.**
