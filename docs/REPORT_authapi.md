# AuthAPI Implementation Report

Date: 24 November 2026
Task: Build AuthAPI for the EMG Rehab backend (Django REST API)

---

## 1. Summary of Changes

The `authentication` folder was converted into a full Django application. It implements the AuthAPI services defined in SDD section 4 and the security rules from SDD section 3.5.

All tests passed:
- `authentication`: 14 tests passed.
- `data_access`: 10 tests passed.
- Total: 24 tests passed.

---

## 2. Files Created or Changed

### Created files:
1. `backend-service/authentication/__init__.py`
   Empty file marking the package.
2. `backend-service/authentication/apps.py`
   App configuration with `name = "authentication"`.
3. `backend-service/authentication/authentication.py`
   Custom DRF authentication class (`RoleTokenAuthentication`) and principal object (`AuthPrincipal`).
4. `backend-service/authentication/permissions.py`
   Custom role-based permissions (`IsPhysiotherapist`, `IsPatient`).
5. `backend-service/authentication/views.py`
   Four API views: `LoginView`, `RefreshTokenView`, `LogoutView`, and `CheckTokenView`.
6. `backend-service/authentication/urls.py`
   URL patterns for `/api/auth/login/`, `/api/auth/refresh/`, `/api/auth/logout/`, and `/api/auth/check/`.
7. `backend-service/authentication/tests.py`
   14 unit and integration tests covering login, lockout, tokens, cookies, refresh, blacklist, check, and permissions.

### Changed files:
1. `backend-service/config/settings.py`
   - Added `from datetime import timedelta`.
   - Added `"rest_framework_simplejwt.token_blacklist"` to `INSTALLED_APPS`.
   - Added `"authentication"` to `INSTALLED_APPS`.
   - Added `MAX_FAILED_LOGINS = 5` and `LOCKOUT_MINUTES = 15`.
   - Added `SIMPLE_JWT` configuration dictionary.
   - Added `REST_FRAMEWORK` settings with `RoleTokenAuthentication` and `ScopedRateThrottle`.
2. `backend-service/config/urls.py`
   - Added route `path('api/auth/', include('authentication.urls'))`.

---

## 3. Settings Added

The following settings were added to `backend-service/config/settings.py`:

```python
# --- Authentication and Lockout Settings ---
MAX_FAILED_LOGINS = 5       # [from SDD]
LOCKOUT_MINUTES = 15        # [from SDD]

# --- SimpleJWT ---
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),   # [my decision]
    "REFRESH_TOKEN_LIFETIME": timedelta(minutes=30),  # [from SDD]
    "ROTATE_REFRESH_TOKENS": True,                    # [my decision]
    "BLACKLIST_AFTER_ROTATION": True,                 # [my decision]
}

# --- Django REST Framework ---
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "authentication.authentication.RoleTokenAuthentication",  # [my decision]
    ),
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.ScopedRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "login": "20/minute",                                     # [my decision]
    },
}
```

---

## 4. Endpoints

All endpoints are hosted under `/api/auth/`.

### 1. POST `/api/auth/login/`
- Service: `login(username, password)`
- Description: Validates credentials, checks lockout, generates access and refresh tokens.
- Throttle: 20 attempts/minute per IP [my decision].

#### Request example:
```json
POST /api/auth/login/
Content-Type: application/json

{
  "username": "dr_smith",
  "password": "SecretPassword123!",
  "role": "physiotherapist"
}
```

#### Response example (Physiotherapist):
- HTTP status: `200 OK`
- Header: `Set-Cookie: refresh_token=<token>; HttpOnly; Path=/api/auth/; SameSite=Lax`
  - The cookie is `HttpOnly` [from SDD], `Secure` [from SDD] (set only when `DEBUG` is False, so it works on local http), has the `SameSite` attribute [from SDD] with the value `Lax` [my decision], and `Path=/api/auth/` [my decision].
- Body:
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "role": "physiotherapist",
  "user_id": 1
}
```

#### Response example (Patient):
- HTTP status: `200 OK`
- Refresh token delivered in JSON body [my decision]; tokens kept in memory for Unity [from SDD].
- Body:
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "role": "patient",
  "user_id": 4
}
```

#### Error responses:
- Invalid fields: `400 Bad Request` with `{"detail": "username, password, and a valid role ('physiotherapist' or 'patient') are required."}`
- Wrong username or wrong password: `401 Unauthorized` with generic error message `{"detail": "Invalid username or password."}` [from SDD]
- Account locked: `429 Too Many Requests` [my decision] with `{"detail": "Account temporarily locked. Try again later."}`

---

### 2. POST `/api/auth/refresh/`
- Description: Validates the refresh token, verifies the user still exists in PostgreSQL, rotates the refresh token and blacklists the old token [my decision], and issues a new access token.
- Input: Reads the refresh token from the `refresh_token` cookie (physiotherapist) or from JSON body `{"refresh": "..."}` (patient).

#### Request example (Patient body):
```json
POST /api/auth/refresh/
Content-Type: application/json

{
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

#### Request example (Physiotherapist cookie):
```http
POST /api/auth/refresh/
Cookie: refresh_token=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

#### Response example (Patient):
- HTTP status: `200 OK`
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "role": "patient",
  "user_id": 4
}
```

#### Response example (Physiotherapist):
- HTTP status: `200 OK`
- Header: `Set-Cookie: refresh_token=<new_rotated_token>; HttpOnly; Path=/api/auth/; SameSite=Lax`
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "role": "physiotherapist",
  "user_id": 1
}
```

#### Error responses:
- Missing, expired, or blacklisted token: `401 Unauthorized` with `{"detail": "Invalid or expired token."}`

---

### 3. POST `/api/auth/logout/`
- Service: `logout(token)` [from SDD]
- Description: Blacklists the refresh token (read from cookie or body) [my decision] and deletes the `refresh_token` cookie.
- Return: `204 No Content`
- Idempotent: If the token is missing or already invalid, it still returns `204 No Content` [my decision].

#### Request example:
```json
POST /api/auth/logout/
Content-Type: application/json

{
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

#### Response example:
- HTTP status: `204 No Content`
- Header: `Set-Cookie: refresh_token=; Max-Age=0; Path=/api/auth/`
- Body: empty

---

### 4. POST `/api/auth/check/`
- Service: `checkToken(token)` [from SDD]
- Description: Verifies the access token using `RoleTokenAuthentication`.
- Header: `Authorization: Bearer <access_token>`

#### Request example:
```http
POST /api/auth/check/
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

#### Response example (valid token):
- HTTP status: `200 OK`
```json
{
  "valid": true,
  "role": "physiotherapist",
  "user_id": 1
}
```

#### Response example (invalid, expired, or missing token):
- HTTP status: `401 Unauthorized`
```json
{
  "valid": false
}
```

---

## 5. Lockout Flow

1. When a login request arrives, the view uses the `role` field from the request body to pick the table (`Physiotherapist` or `Patient`), and then looks up the user by `username`.
2. If the user does not exist, the view executes a dummy password hash calculation (`check_password(password, make_password(...))`) [my decision]. This prevents attackers from measuring server response times to enumerate usernames. The endpoint returns `401 Unauthorized` with the generic error message `"Invalid username or password."` [from SDD].
3. If the user exists:
   - Check if `locked_until > now`. If yes, return `429 Too Many Requests` [my decision] with `"Account temporarily locked. Try again later."`. Even the correct password will be rejected.
   - If `locked_until <= now` (a previous lockout period has passed), clear `locked_until` and reset `failed_attempts` to 0 [my decision].
4. Verify the password with `user.check_password(password)`.
5. If the password is wrong:
   - First, increment `failed_attempts` using an atomic SQL update `F("failed_attempts") + 1` [from SDD].
   - Then, read the updated value directly from the database (`values_list("failed_attempts", flat=True)`) to avoid stale reads under concurrent attempts (SDD sync issue 9).
   - If that count reaches `MAX_FAILED_LOGINS` (5), set `locked_until = now + 15 minutes` in a second update [from SDD].
   - Return `401 Unauthorized` with the generic error message `"Invalid username or password."` [from SDD].
6. If the password is correct:
   - Update `failed_attempts = 0` and `locked_until = None` in a single database update.

---

## 6. Token Design and Why

### 1. Delivery: Cookie vs JSON Body
- **Physiotherapist (Web Dashboard)**: Refresh tokens are delivered via a cookie that is `HttpOnly` [from SDD], `Secure` [from SDD] (set only when `DEBUG` is False, so it works on local http), has the `SameSite` attribute [from SDD] with the value `Lax` [my decision], and `Path=/api/auth/` [my decision]. JavaScript running in the browser cannot access this cookie, protecting it against Cross-Site Scripting (XSS) attacks.
- **Patient (Unity Game)**: The Unity game runs as a native desktop application without a browser cookie jar. Delivering the refresh token in the JSON response body [my decision] allows the game to store it in memory for its active session [from SDD].

### 2. 30-Minute Inactivity Window
- `ACCESS_TOKEN_LIFETIME = 15 minutes` [my decision].
- `REFRESH_TOKEN_LIFETIME = 30 minutes` [from SDD].
- `ROTATE_REFRESH_TOKENS = True` and `BLACKLIST_AFTER_ROTATION = True` [my decision].
- **Why**: Every time the client refreshes its token, simplejwt issues a new 30-minute refresh token and blacklists the previous one. If a user performs no activity for 30 consecutive minutes, the current refresh token expires. The user is then logged out and must log in again, satisfying the 30-minute inactivity requirement [from SDD].

### 3. Claims inside the Token
- Both `RefreshToken` and `AccessToken` carry custom claims [from SDD]:
  - `user_id`: primary key integer (`physio_id` or `patient_id`).
  - `role`: string `"physiotherapist"` or `"patient"`.
- The authentication class (`RoleTokenAuthentication`) loads the user from the database on each request using `role` and `user_id`, to confirm the user still exists.

---

## 7. Authentication and Permission Classes

- `RoleTokenAuthentication` (`authentication/authentication.py`):
  Extracts `Bearer <token>`, decodes claims via `AccessToken`, verifies the user exists in `Physiotherapist` or `Patient`, and attaches an `AuthPrincipal` to `request.user`.
- `AuthPrincipal`:
  Object providing `is_authenticated = True`, `role`, `id`, and the underlying `instance` (the model instance) [my decision].
- `IsPhysiotherapist` (`authentication/permissions.py`):
  Ensures `request.user.role == "physiotherapist"`.
- `IsPatient` (`authentication/permissions.py`):
  Ensures `request.user.role == "patient"`.

---

## 8. What is NOT Done Yet

- Physiotherapist management endpoints (`PatientAPI`: register patient, list patients, patient details).
- Session upload and session history endpoints (`SessionAPI`).
- Progress calculation service.
- Frontend React authentication client (Axios interceptor, cookie handling, login form).
- Creating physiotherapist accounts in the Django admin under Physiotherapists (not with `createsuperuser`, which is only for admin superusers).

---

## 9. Design Choices to Confirm

| Design Choice | Source | Notes |
|---|---|---|
| Lockout 5 attempts / 15 minutes | From SDD | Configured in `settings.py` |
| Atomic update using `F()` expression | From SDD | Prevents race condition described in SDD sync issue 9 |
| Generic error message ("Invalid username or password.") | From SDD | Prevents account enumeration |
| HttpOnly, Secure, SameSite cookie for physiotherapist refresh token | From SDD | Protects dashboard refresh token against XSS |
| Tokens in memory for Unity | From SDD | Patient client holds tokens in application memory |
| Claims user_id and role in JWT | From SDD | Carried in token payloads |
| checkToken and logout API services | From SDD | Defined in SDD section 4 |
| 30-minute inactivity logout | From SDD | Enforced via refresh token lifetime |
| Access token lifetime (15 minutes) | My decision | Balanced between security and refresh frequency |
| Login rate limit of 20/minute per IP | My decision | Rate limiting per IP is from SDD; the number 20 is my decision. |
| Token rotation and blacklisting | My decision | Implemented via SimpleJWT blacklist app |
| SameSite value Lax | My decision | Balances CSRF protection and UX |
| Cookie path=/api/auth/ | My decision | Restricts cookie transmission to auth endpoints only |
| Cookie name `refresh_token` | My decision | Standard naming; endpoints accept `refresh_token` or `refresh` |
| Patient refresh token in JSON body | My decision | Chosen mechanism for Unity client delivery |
| Dummy password check on non-existent username | My decision | Mitigates timing attacks |
| HTTP 429 status for locked accounts | My decision | Standard HTTP status code for rate limiting / lockout |
| Logout returns 204 even if token is invalid or missing | My decision | Makes logout safe and idempotent |
| Custom `AuthPrincipal` with `.instance` attribute | My decision | Allows downstream views to access the model object via `request.user.instance` |

---

## 10. Exact Commands to Run

Run all commands from `C:\Projects\emg-rehab-dashboard\backend-service` in PowerShell with the virtual environment activated:

```powershell
# 1. Navigate to backend-service and activate the virtual environment
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1

# 2. Run system configuration check
python manage.py check

# 3. Apply the token_blacklist database migrations to PostgreSQL
# (This creates the outstanding and blacklisted token tables in the emg_rehab database)
python manage.py migrate

# 4. Run the test suite for the authentication app
python manage.py test authentication -v 2

# 5. Run the test suite for the data_access app to confirm no regressions
python manage.py test data_access -v 2
```
