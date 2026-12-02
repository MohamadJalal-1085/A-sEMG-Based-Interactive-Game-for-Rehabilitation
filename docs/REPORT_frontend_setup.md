# Frontend Setup Report

Date: 25-26 November 2026
Task: Frontend setup for the EMG Rehab web dashboard (React + Vite)

---

## Summary

The frontend setup delivers the following capabilities across eight progressive stages:

- The React and Vite project skeleton with the `/api` development proxy.
- The centralized API Client with in-memory access token storage and automatic refresh on HTTP 401.
- The global authentication state (`AuthContext`) with a single-run start-up session check.
- Client-side routing with `react-router-dom` and route protection (`ProtectedRoute`).
- The full Login page adhering to the RAD wireframe layout with form validation and error handling.
- The dashboard layout shell with a persistent sidebar and top bar, responsive on mobile devices.
- The Session Handler with physical activity tracking and a 30-minute idle logout.

### Installed Packages

All packages are pinned to exact versions in `package.json`:

- `react`: `19.3.1`
- `react-dom`: `19.3.1`
- `vite`: `8.3.7`
- `@vitejs/plugin-react`: `6.3.0`
- `axios`: `1.21.1`
- `react-router-dom`: `7.18.5`

### Stages Overview

| Stage | What it adds |
|---|---|
| Stage 1 | Project skeleton (React, Vite, dev proxy, build setup) |
| Stage 2 | API Client (`apiClient.js` with axios interceptors and in-memory token) |
| Stage 3 | Global auth state (`AuthContext.jsx` with start-up check and StrictMode guard) |
| Stage 4 | Routing and route guard (`react-router-dom` and `ProtectedRoute.jsx`) |
| Stage 5 | Full Login page (`LoginPage.jsx` and `LoginPage.css`) |
| Stage 6 | Dashboard shell layout and patient list frame (`Layout.jsx` and `PatientListPage.jsx`) |
| Stage 7 | Session Handler (`SessionHandler.jsx` with idle timer and keep-alive ping) |
| Stage 8 | Cleanup (removal of temporary demo panel and unused diagnostic code) |

Stages 2 to 7 describe tests that used a temporary demo panel. The panel was removed in Stage 8. Those tests are kept as history; see Stage 8 for the checks that still apply.

---

## Stage 1: Project skeleton

### 1. Summary of What Was Done

The basic project skeleton for the web dashboard was created inside `web-dashboard/`.
The build was tested using `npm run build` and succeeded with zero errors.

### 2. Files Created

All files were created inside `web-dashboard/`:

1. `web-dashboard/package.json`
   Defines the project name, scripts (`dev`, `build`, `preview`), and pinned dependencies.
2. `web-dashboard/index.html`
   The single HTML entry point hosting the `<div id="root"></div>` mount node.
3. `web-dashboard/vite.config.js`
   Configures the React plugin, sets the dev server to port 5173, and sets up a proxy from `/api` to `http://127.0.0.1:8000`.
4. `web-dashboard/src/main.jsx`
   Mounts the root React component into the DOM in StrictMode.
5. `web-dashboard/src/App.jsx`
   Displays the application title, running status, and a temporary backend connection test block.

Existing files and folders (`README.md`, `src/pages/.gitkeep`, `src/services/.gitkeep`, `src/auth/.gitkeep`, `src/components/.gitkeep`) were kept untouched.
A local `.gitignore` was not created because the repository root `.gitignore` already ignores `node_modules/` and `dist/`.

### 3. Package Versions

All packages are pinned to exact versions (no `^` or `~`), and none were published within the last 14 days:

- `react`: `19.3.1` (published 14 October 2026)
- `react-dom`: `19.3.1` (published 14 October 2026)
- `vite`: `8.3.7` (published 9 November 2026)
- `@vitejs/plugin-react`: `6.3.0` (published 9 November 2026)

### 4. How the Proxy Works

The Vite development server is configured with a proxy rule in `vite.config.js`:

```javascript
server: {
  port: 5173,
  proxy: {
    "/api": {
      target: "http://127.0.0.1:8000",
      changeOrigin: true,
    },
  },
}
```

When frontend code calls `fetch("/api/auth/check/")`, the browser sends the request to the Vite dev server at `http://localhost:5173/api/auth/check/`.
Vite forwards this request to the Django backend at `http://127.0.0.1:8000/api/auth/check/` and returns the backend response to the browser.
This avoids cross-origin browser restrictions in development and allows HttpOnly cookies on path `/api/auth/` to be sent and received transparently.

### 5. Temporary Backend Test Block

`App.jsx` contains a test block marked with `// TEMPORARY - remove later`.
It provides a "Test backend connection" button that issues a `POST` request to `/api/auth/check/` without credentials:
- If the Django backend is running, the page displays HTTP status `401` and JSON answer `{"valid": false}`.
- If the Django backend is offline, the page catches the network failure and displays "Cannot reach the backend."

### 6. Design Choices

| Choice | Classification | Notes |
|---|---|---|
| React as dashboard framework | from SDD | SDD section 3.1 (Overview) and Table 3.3-2 (Off-the-shelf components) |
| Vite build tool | my decision | Fast development server and lightweight bundling |
| Dev server port 5173 | my decision | Matches Vite standard and backend CORS allowed origins |
| Backend proxy `/api` -> `http://127.0.0.1:8000` | my decision | Simplifies development requests and cookie handling |
| Folder layout under `src/` | my decision | Prepares structure for auth, pages, services, components |
| Temporary connection test block | my decision | Quick visual verification that frontend and backend communicate |

### 7. What is NOT Done Yet

- User authentication state management and token storage.
- Login page and logout flow.
- Client-side routing.
- API service layer (Axios or fetch wrapper).
- Patient management views (Patient List, Add Patient form, Patient Overview).
- UI component styling and CSS design system.

### 8. Exact Commands to Run

To run both services and test the connection, open two PowerShell terminals:

#### Terminal 1: Start Django Backend
```powershell
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

#### Terminal 2: Start React Frontend
```powershell
cd C:\Projects\emg-rehab-dashboard\web-dashboard
npm run dev
```

Then open `http://localhost:5173` in a web browser and click "Test backend connection".

---

## Stage 2: API Client

### 1. Summary of What Was Done

The centralized API Client was implemented in `web-dashboard/src/services/apiClient.js` using Axios.
It manages in-memory JWT access tokens, attaches Authorization headers, automatically handles 401 token refresh via the HttpOnly cookie, prevents infinite retry loops, and unifies network error handling.
The temporary test block in `src/App.jsx` was replaced with an API Client demo panel allowing manual testing of login, check token, refresh, and logout.

### 2. Files Created or Changed

1. `web-dashboard/package.json` (modified)
   Added dependency `axios` pinned to exact version `1.21.1`.
2. `web-dashboard/src/services/.gitkeep` (deleted)
   Removed as `src/services/` now contains code.
3. `web-dashboard/src/services/apiClient.js` (created)
   Axios instance, in-memory token state, request/response interceptors, and exported auth helper functions (`login`, `logout`, `refresh`, `checkToken`, `setAccessToken`, `getAccessToken`, `setAuthFailureHandler`).
4. `web-dashboard/src/App.jsx` (modified)
   Replaced stage 1 test block with an interactive API Client demo panel with 2 inputs, 4 action buttons, and token status indicator.

### 3. Package Versions

The new dependency added in this stage:
- `axios`: `1.21.1` (published 9 November 2026, published more than 14 days before the check on 25 November 2026)

### 4. How the Interceptors Work

1. **Request Interceptor (Bearer Token Attachment)**:
   Before every outgoing request, the interceptor checks the in-memory variable `accessToken`. If present, it attaches `Authorization: Bearer <accessToken>`.
2. **Response Interceptor (Network Error Handling)**:
   If the backend is offline or unreachable (`error.response` is undefined), or if the response status is 502, 503, or 504 (because the Vite dev proxy answers 502 when the backend is stopped), the interceptor flags the failure with `error.isNetworkError = true`, sets `error.message = "Cannot reach the server."`, and rejects the promise.
3. **Response Interceptor (401 Refresh and Retry)**:
   When an API request fails with status 401:
   - It checks whether the request URL contains `/api/auth/login/`, `/api/auth/refresh/`, or `/api/auth/logout/`. If so, it immediately rejects to prevent infinite refresh loops.
   - It checks whether `config._retry` is already true. If so, it rejects so a request is never retried more than once.
   - If eligible, it marks `config._retry = true` and initiates token refresh via `POST /api/auth/refresh/`.
4. **Shared Refresh Promise**:
   If multiple parallel requests return 401 simultaneously, they do not trigger separate refresh calls. Instead, the first request creates a single `refreshPromise` which is reused by all concurrent callers. Once the promise resolves with a new access token, each waiting request updates its `Authorization` header and retries once.
5. **Session Expiry on Refresh Failure**:
   If the refresh call itself fails with status 401, the session has expired. The interceptor clears `accessToken = null` and invokes the optional `authFailureHandler` callback so the UI layer can transition to logged-out state.

### 5. Design Choices

| Choice | Classification | Notes |
|---|---|---|
| API Client as sole communication layer with backend | from SDD | SDD section 3.2 (Web Dashboard): pages talk to the backend only through the API Client |
| Access token stored in memory only | from SDD | SDD section 3.5: access token kept in memory, never in web storage |
| Refresh token in HttpOnly cookie | from SDD | SDD section 3.5: refresh token in HttpOnly SameSite cookie |
| Clear error message when backend cannot be reached | from SDD | SDD section 3.7, Table 3. Covers a stopped backend (502 from the dev proxy) and no response. The retry button was built later: in Stage 4 (protected pages) and Stage 5 (login page). |
| Axios as HTTP client library | my decision | Provides built-in interceptors and unified request/response handling |
| Request and response interceptors | my decision | Automates header attachment, token refresh, and retry logic |
| Shared pending promise for concurrent refreshes | my decision | Prevents race conditions and multiple refresh requests |
| Exclusion of auth lifecycle URLs from retry logic | my decision | Prevents infinite retry loops on login, refresh, and logout |
| Single request retry using `_retry` flag | my decision | Standard pattern to prevent repeated retries of failing endpoints |
| Fixed physiotherapist role in `login()` | my decision | Web dashboard is exclusive to physiotherapists |
| Temporary demo panel in `App.jsx` | my decision | Interactive tool to test API Client functions before UI development |

### 6. What is NOT Done Yet

- Client-side routing with `react-router-dom`.
- Authentication context (`AuthContext`) and protected route guards.
- Login page UI with form validation.
- Physiotherapist dashboard pages (Patient List, Add Patient form, Patient Overview).
- Session upload and history views.
- UI styling and design components.

### 7. How to Run and Test

Open two PowerShell terminals:

#### Terminal 1: Start Django Backend
```powershell
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

#### Terminal 2: Start React Frontend
```powershell
cd C:\Projects\emg-rehab-dashboard\web-dashboard
npm run dev
```

Open `http://localhost:5173` in a web browser. Test each button in the API Client Demo Panel:

1. **Check token (before login)**:
   Click "Check token" without logging in.
   - Expected status: `401`
   - Error text displayed by panel: `"Request failed with status code 401"` (the generic axios message; the backend body is `{"valid": false}` but the panel does not display it).
   - Access token in memory: `no`
2. **Login**:
   Enter username `dr_lina` and the test password set in the Django admin, then click "Login".
   - Expected status: `200`
   - Expected data: `{"role": "physiotherapist", "user_id": 1}`
   - Access token in memory: `yes`
3. **Check token (after login)**:
   Click "Check token".
   - Expected status: `200`
   - Expected data: `{"valid": true, "role": "physiotherapist", "user_id": 1}`
   - Access token in memory: `yes`
4. **Refresh now**:
   Click "Refresh now".
   - Expected status: `200`
   - Expected data: `{"role": "physiotherapist", "user_id": 1}`
   - Access token in memory: `yes` (updated with rotated token)
5. **Logout**:
   Click "Logout".
   - Expected status: `204` (the backend returns 204 with no body).
   - Displayed data: `{"message": "Logged out successfully"}` (this text comes from `App.jsx`, not from the backend).
   - Access token in memory: `no`
   - Subsequent "Check token" returns status `401`.
6. **Network Error Test**:
   Stop the Django backend in Terminal 1 (`Ctrl + C`), then click any button.
   - Expected error: `Cannot reach the server.`
   - Expected status: `502` (because the Vite dev proxy returns 502 when the backend is stopped) or `Network Error` (if no response is received).


---

## Stage 3: Auth state

### 1. Overview and Purpose

Stage 3 introduces global authentication state management using a React Context (`AuthContext`). It consumes the underlying API client methods from Stage 2 and provides reactive state (`status`, `user`, `errorMessage`) and authentication actions (`login`, `logout`, `retry`) to dashboard components through the `useAuth()` hook.

### 2. Files Created or Changed

- `web-dashboard/src/auth/AuthContext.jsx`: Created authentication context, provider component, and `useAuth()` custom hook.
- `web-dashboard/src/auth/.gitkeep`: Removed now that `AuthContext.jsx` resides in the directory.
- `web-dashboard/src/main.jsx`: Wrapped `<App />` with `<AuthProvider>`.
- `web-dashboard/src/App.jsx`: Updated the temporary demo panel to display reactive auth status, user information, and wire buttons to `useAuth()`.

### 3. How the States Work

The context maintains four discrete lifecycle states via `status`:

1. `loading`: Initial state on application mount while verifying whether an active session cookie exists.
2. `authenticated`: Active session confirmed; `user` object holds `{ id, role }`.
3. `unauthenticated`: No valid session exists (initial refresh returned 401 or user logged out); `user` is `null`.
4. `unreachable`: Backend service is offline or unreachable on start-up; `errorMessage` is set to `"Cannot reach the server."`.

### 4. Start-up Refresh and React StrictMode Single-Run Guard

1. **Start-up Token Verification**:
   When the web dashboard mounts, `AuthContext` calls `refresh()` once. The browser automatically transmits the HttpOnly refresh cookie; JavaScript never reads or handles the refresh token directly.
2. **StrictMode Double Mount**:
   In development mode, React StrictMode mounts and unmounts components twice to detect side effects.
3. **Single-Run Guard Rationale**:
   SimpleJWT rotates and blacklists refresh tokens on every refresh. If two rapid refresh calls occur in parallel, the second call fails with HTTP 401 because the first call already consumed and blacklisted the initial token.
4. **Module-Level Promise Caching**:
   `AuthContext.jsx` maintains a module-level variable `initRefreshPromise`. Both mount runs share this single promise, ensuring only one `POST /api/auth/refresh/` HTTP request is dispatched per page load. Calling `retry()` clears this cached promise (`initRefreshPromise = null`) before running the check again.

### 5. Failure Handler Integration

`AuthContext` registers a listener with `setAuthFailureHandler()` from `apiClient.js` on mount (and unregisters on unmount). When any background API request encounters an expired session and the automatic token refresh fails with 401, the API client triggers this handler, resetting `user` to `null` and `status` to `unauthenticated`.

### 6. Design Choices

| Choice | Classification | Notes |
|---|---|---|
| Asking for new access token at start-up with valid cookie | from SDD | SDD section 3.7 (Web Dashboard start-up): checks existing session on initial load |
| Access token stored in memory only | from SDD | SDD section 3.5: access token kept in memory, never in localStorage/sessionStorage |
| Error behavior when backend is unreachable | from SDD | SDD section 3.7, Table 3: displays clear unreachable error message. The retry button was built later: in Stage 4 (protected pages) and Stage 5 (login page). |
| React Context for auth state management | my decision | Standard React pattern for propagating auth state without prop drilling |
| Four discrete auth status states | my decision | Simplifies UI rendering logic (`loading`, `authenticated`, `unauthenticated`, `unreachable`) |
| Module-level promise guard for StrictMode | my decision | Prevents duplicate refresh requests and token invalidation under React StrictMode |
| apiClient failure handler hookup | my decision | Synchronizes global React auth state when background token refresh fails |
| Demo panel additions in `App.jsx` | my decision | Provides visual controls to verify context state, login, logout, and retry behavior |

### 7. What is NOT Done Yet

- Client-side routing with `react-router-dom`.
- Protected route wrapper components (`RequireAuth`).
- Dedicated Login page component and form validation.
- Automatic 30-minute inactivity timer / idle detection.
- Physiotherapist dashboard pages (Patient List, Patient Overview, Session Upload).
- Production UI layout and design styling.

### 8. How to Run and Test

Open two PowerShell terminals:

#### Terminal 1: Start Django Backend
```powershell
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

#### Terminal 2: Start React Frontend
```powershell
cd C:\Projects\emg-rehab-dashboard\web-dashboard
npm run dev
```

Open `http://localhost:5173` in a web browser:

1. **Initial Unauthenticated Load**:
   Use an incognito window, or click Logout first, because a normal tab may still hold a valid refresh cookie from an earlier login.
   - Panel displays: `Auth status: unauthenticated`, `User: none`.
   - Access token in memory: `no`.
2. **Login via Context**:
   Enter username `dr_lina` and the test password, then click "Login".
   - Panel displays: `Auth status: authenticated`, `User: physiotherapist (id: 1)`.
   - Access token in memory: `yes`.
3. **Session Persistence on Reload (F5)**:
   Press `F5` to reload the page.
   - State briefly shows `Auth status: loading`, then resolves to `Auth status: authenticated` with `User: physiotherapist (id: 1)`.
   - Access token in memory: `yes`.
   - Backend terminal shows exactly **ONE** `POST /api/auth/refresh/` request, confirming the StrictMode single-run guard works.
4. **Logout and Reload**:
   Click "Logout".
   - Panel displays: `Auth status: unauthenticated`, `User: none`.
   - Access token in memory: `no`.
   - Press `F5`. Page reloads and remains `Auth status: unauthenticated` (cookie was cleared).
5. **Backend Unreachable Test**:
   Stop the Django backend in Terminal 1 (`Ctrl + C`).
   - Press `F5` in the browser.
   - Panel displays: `Auth status: unreachable` and error message `"Cannot reach the server."`. The demo panel has a TEMPORARY Retry button that calls `retry()`; the real "Try again" button from the SDD comes with the pages.
   - Restart the backend in Terminal 1 (`python manage.py runserver`), then click "Retry". Status transitions back to `unauthenticated` (or `authenticated` if logged in).


---

## Stage 4: Routing and protected routes

### 1. Overview and Purpose

Stage 4 introduces client-side routing and protected route access control for the web dashboard using `react-router-dom`. It establishes route paths for authentication (`/login`) and the dashboard home (`/`), protecting the dashboard so only authenticated users can access it while handling session loading, unauthenticated redirection, and server unreachable states.

### 2. Files Created or Changed

- `web-dashboard/package.json`: Added pinned dependency `react-router-dom` (`7.18.5`).
- `web-dashboard/src/main.jsx`: Wrapped application tree with `<BrowserRouter>`.
- `web-dashboard/src/App.jsx`: Configured application routes (`/login`, `/`, wildcard redirect).
- `web-dashboard/src/components/ProtectedRoute.jsx`: Created route guard component using `useAuth()`.
- `web-dashboard/src/components/.gitkeep`: Removed now that real components reside in directory.
- `web-dashboard/src/pages/LoginPage.jsx`: Created temporary login page stub for credentials submission.
- `web-dashboard/src/pages/PatientListPage.jsx`: Created placeholder patient list page holding the demo panel.
- `web-dashboard/src/pages/.gitkeep`: Removed now that real pages reside in directory.

### 3. Dependencies

- `react-router-dom`: `7.18.5` (published 27 October 2026, published more than 14 days before the check on 25 November 2026)

### 4. Route Table

| Path | Access Level | Component | Purpose |
|---|---|---|---|
| `/login` | Public (guest) | `LoginPage` | User login form; redirects to `/` if already authenticated |
| `/` | Protected | `ProtectedRoute` &rarr; `PatientListPage` | Physiotherapist dashboard home; redirects to `/login` if unauthenticated |
| `*` | Fallback | Redirect to `/` | Catches all unknown routes and redirects to `/` |

### 5. Protected Route Behavior

The `ProtectedRoute` component evaluates the current `status` from `useAuth()`:

1. `loading`: Displays the text `"Loading..."` while the initial start-up session check completes.
2. `unauthenticated`: Redirects the user to `/login` via `<Navigate to="/login" replace />`.
3. `unreachable`: Remains on the current page, showing the error message `"Cannot reach the server."` and a `"Try again"` button that invokes `retry()`.
4. `authenticated`: Renders the child page (`PatientListPage`).

On `/login`, reciprocal behavior applies:
- `loading`: Displays `"Loading..."`.
- `authenticated`: Redirects to `/` via `<Navigate to="/" replace />`.
- `unreachable`: Displays `"Cannot reach the server."` with the `"Try again"` button.
- `unauthenticated`: Displays the login form.

### 6. Design Choices

| Choice | Classification | Notes |
|---|---|---|
| Opening Login Page when there is no valid session, and opening Patient List Page directly when refresh cookie is still valid | from SDD | SDD section 3.7 (Web Dashboard start-up): routing based on session validity on load |
| Error message with retry button when backend cannot be reached, keeping user on current page | from SDD | SDD section 3.7, Table 3: retains current route, displays unreachable error, provides retry button |
| react-router-dom for client-side routing | my decision | Standard declarative routing library for React single-page applications |
| Route paths `/login` and `/` | my decision | Minimal, standard route structure separating authentication from dashboard views |
| Route guard wrapper component (`ProtectedRoute`) | my decision | Reusable higher-order guard enforcing auth requirements on child routes |
| Wildcard `*` redirect to `/` | my decision | Gracefully catches all unmatched URLs and forwards to the root entry point |
| Temporary stub `LoginPage` | my decision | Lightweight login form enabling authentication flow testing prior to full UI implementation |
| Moving demo panel to `PatientListPage` | my decision | Relocates diagnostic controls inside protected area while removing login inputs now handled on `/login` |

### 7. What is NOT Done Yet

- Full Login page design with RAD layout, branding, and field-level validation (comes in Stage 5).
- Application layout shell, navigation bar, and sidebar navigation.
- 30-minute automatic idle/inactivity logout timer.
- Patient list table, search, filtering, and detail navigation.
- Patient creation and EMG session upload views.

### 8. How to Run and Test

Open two PowerShell terminals:

#### Terminal 1: Start Django Backend
```powershell
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

#### Terminal 2: Start React Frontend
```powershell
cd C:\Projects\emg-rehab-dashboard\web-dashboard
npm run dev
```

Open a web browser and execute the following test steps:

1. **Logged out, open `/`**:
   Navigate to `http://localhost:5173/` while unauthenticated.
   - Expected result: Automatically redirected to `http://localhost:5173/login`.
2. **Log in on `/login`**:
   On `http://localhost:5173/login`, enter username `dr_lina` and test password, then click "Log in".
   - Expected result: Transitions to `authenticated` and automatically navigates to `http://localhost:5173/` showing "My Patients".
3. **Press F5 (page reload)**:
   Press `F5` while on `http://localhost:5173/`.
   - Expected result: Stays on `http://localhost:5173/` showing "My Patients" with `Auth status: authenticated`.
4. **Open `/login` while logged in**:
   Navigate manually to `http://localhost:5173/login` in the address bar.
   - Expected result: Automatically redirects back to `http://localhost:5173/`.
5. **Logout**:
   Click the "Logout" button on the patient list page.
   - Expected result: Status transitions to `unauthenticated` and automatically redirects to `http://localhost:5173/login`.
6. **Open `/nonsense`**:
   Enter `http://localhost:5173/nonsense` in the address bar.
   - Expected result: Redirects to `/`, which (if logged out) redirects to `http://localhost:5173/login`. If logged in, redirects to `/` ("My Patients").
7. **Stop backend and press F5**:
   Stop the backend in Terminal 1 (`Ctrl + C`), then press `F5` on `http://localhost:5173/`.
   - Expected result: Shows `"Cannot reach the server."` with a `"Try again"` button, remaining on `/`.
8. **Start backend and click "Try again"**:
   Start the backend in Terminal 1 (`python manage.py runserver`), then click "Try again".
   - Expected result: Status recovers; redirects to `/login` (or remains on `/` if an active refresh cookie is present).


---

## Stage 5: Login page

### 1. Overview and Purpose

Stage 5 replaces the temporary login stub with the full Login page adhering to the black-and-white wireframe specification from RAD section 3.4.4, Figure 6 (login screen mockup) and UC-02. It provides user credential submission, responsive layout, accessible form attributes, request status feedback, and precise error handling for all authentication failure cases.

### 2. Files Created or Changed

- `web-dashboard/src/pages/LoginPage.jsx`: Replaced stub with full component featuring username auto-focus, responsive form, disabled states, and error handling.
- `web-dashboard/src/pages/LoginPage.css`: Created plain CSS stylesheet for centered card, logo box, wireframe styling, and responsive mobile widths.

### 3. Page Layout

- **Container**: Full-height viewport (`min-height: 100vh`) with light grey background (`#f5f5f5`), centering the login card horizontally and vertically.
- **Card**: Clean white background (`#ffffff`), subtle grey border, rounded corners, and constrained width (`max-width: 400px`, `width: 100%`) ensuring full responsiveness without horizontal scrollbars on mobile devices.
- **Logo Box**: Simple bordered badge at the top displaying `"EMG REHAB DASHBOARD"` (RAD section 3.4.4, Figure 6 (login screen mockup)).
- **Headings**: Primary heading `"Welcome back"` accompanied by subtitle `"Log in to continue"`.
- **Form Fields**: Vertical stack with visible labels (`"Username"` and `"Password"`). Includes `autoComplete="username"` and `autoComplete="current-password"`, with automatic cursor focus placed on the username field on mount.
- **Submit Button**: Full-width black button with text `"Log in"`, dynamically switching to `"Logging in..."` while request is in flight.

### 4. Error Cases and Exact Messages

All error alerts are rendered in a dedicated red alert container (`role="alert"`) positioned above the submit button:

1. **Network Error (`error.isNetworkError`)**:
   - Exact message: `"Cannot reach the server."`
   - Actions: Displays a `"Try again"` button that immediately re-submits the form. Preserves both the username and password values in the inputs.
2. **Invalid Credentials (HTTP 401)**:
   - Exact message: `"Invalid username or password."` (shown exactly as returned in `error.response.data.detail`).
   - Actions: Clears only the password field, keeping the entered username intact.
3. **Account Lockout (HTTP 429)**:
   - Exact message: `"Account temporarily locked. Try again later."` (shown exactly as returned in `error.response.data.detail`).
   - Actions: Clears only the password field, keeping the entered username intact.
4. **Unexpected Server Errors (HTTP 400 or generic failure)**:
   - Exact message: A 400 shows the backend's own detail text (it cannot happen from this form because both fields are required and the role is fixed); other unexpected errors show `"Something went wrong. Please try again."`.
5. **Typing / Resubmission Behavior**:
   - Modifying either the username or password input immediately dismisses the active error alert.

### 5. Design Choices

| Choice | Classification | Notes |
|---|---|---|
| Login Page as a component of the Web Dashboard | from SDD | SDD section 3.2: Login Page handles user authentication for dashboard access |
| Generic error message that does not say which field was wrong, shown exactly as backend sends it | from SDD | SDD section 3.5: Prevents user enumeration attacks by displaying generic backend detail |
| Error message with retry option when backend cannot be reached | from SDD | SDD section 3.7, Table 3: Network failures provide a retry action without resetting inputs. Also RAD UC-02 ALT 3c (server cannot be reached; the user can try again). |
| Layout and texts of the mockup (RAD section 3.4.4, Figure 6 (login screen mockup)) and alternative flows ALT 3a, 3b, 3c of UC-02 | from RAD | RAD section 3.4.4, Figure 6 (login screen mockup) wireframe layout (logo box, headings, full-width button) and UC-02 error handling flows |
| Plain CSS for styling | my decision | Self-contained, lightweight stylesheet without external CSS dependencies or CDN links |
| Disabled button rules | my decision | Button disabled when submitting or when username (trimmed) or password is empty |
| Clearing only password field on auth errors | my decision | Preserves entered username for smoother user correction |
| Autocomplete attributes on credentials fields | my decision | Enables browser password manager integration (`autoComplete="username"` and `autoComplete="current-password"`) |
| Auto-focus on username field | my decision | Enhances usability by placing keyboard focus directly in the first field on load |

### 6. What is NOT Done Yet

- Application layout shell, top navigation bar, and sidebar navigation.
- 30-minute automatic idle/inactivity logout timer.
- Patient list table, search, filtering, and detail navigation.
- Patient creation and EMG session upload views.

### 7. How to Run and Test

Open two PowerShell terminals:

#### Terminal 1: Start Django Backend
```powershell
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

#### Terminal 2: Start React Frontend
```powershell
cd C:\Projects\emg-rehab-dashboard\web-dashboard
npm run dev
```

Open a web browser at `http://localhost:5173/login` (or log out first if currently logged in) and test each scenario:

1. **Empty fields**:
   Leave username or password blank.
   - Expected result: The "Log in" button remains disabled.
2. **Wrong password**:
   Enter username `dr_lina` and an incorrect password, then click "Log in".
   - Expected result: Displays `"Invalid username or password."` in the red alert box. The password field is cleared; the username `dr_lina` remains in the input.
3. **Unknown username**:
   Enter username `unknown_doctor` and any password, then click "Log in".
   - Expected result: Displays `"Invalid username or password."` in the red alert box. The password field is cleared.
4. **Button state while request runs**:
   Observe the button during submission.
   - Expected result: The button displays `"Logging in..."` and is disabled while the request is in flight.
5. **Correct login**:
   Enter username `dr_lina` and the test password, then submit.
   - Expected result: Transitions to `authenticated` and navigates to the Patient List page (`/`) showing "My Patients".
6. **Backend stopped then Log in**:
   Stop the backend in Terminal 1 (`Ctrl + C`). Return to `/login`, enter credentials, and click "Log in".
   - Expected result: Displays `"Cannot reach the server."` with a `"Try again"` button. Both username and password fields keep their entered values.
7. **Backend started then "Try again"**:
   Start the backend in Terminal 1 (`python manage.py runserver`), then click "Try again".
   - Expected result: Form re-submits the existing credentials and successfully logs in, navigating to `/`.
8. **Phone width check**:
   Open browser Developer Tools, toggle device emulation to mobile view (e.g. iPhone / 375px width).
   - Expected result: The card shrinks smoothly to fit the screen; no horizontal scrolling occurs.
9. **Account Lockout (do this step LAST because it locks the account for 15 minutes)**:
   Enter wrong passwords consecutively for `dr_lina`.
   - The 1st to 5th wrong attempts each show `"Invalid username or password."` (the 5th one also sets the lock).
   - The 6th attempt shows `"Account temporarily locked. Try again later."`, even with the correct password.
   - Unlock note: In the Django admin open "Physiotherapists" (not "Users"), open `dr_lina`, set `failed_attempts` to 0, clear `locked_until`, and save.


---

## Stage 6: Layout

### 1. Overview and Purpose

Stage 6 implements the dashboard shell layout (sidebar and top bar) and the Patient List page frame following the black-and-white wireframe specification from RAD section 3.4.4, Figure 7 (patient list mockup). It nests protected dashboard routes within a persistent layout component using React Router's `<Outlet />`, displays authenticated physiotherapist session metadata, provides desktop and mobile responsive navigation, and establishes the placeholder patient table frame.

### 2. Files Created or Changed

- `web-dashboard/src/components/Layout.jsx`: Created layout shell component with sidebar, top bar, and nested page `<Outlet />`.
- `web-dashboard/src/components/Layout.css`: Created plain CSS styling for desktop sidebar and mobile horizontal top strip under 700px.
- `web-dashboard/src/App.jsx`: Updated routing structure so `ProtectedRoute` wraps `Layout`, with `PatientListPage` as the index child route.
- `web-dashboard/src/pages/PatientListPage.jsx`: Updated page with "My Patients" header, disabled "Add new patient" action, disabled search input, empty patient table frame, and the diagnostic demo panel.
- `web-dashboard/src/pages/PatientListPage.css`: Created plain CSS styling for page header, search bar, table layout, and empty-state display.

### 3. Layout Structure and Route Structure

- **Sidebar (Left on desktop)**:
  - Top: Bordered logo box displaying `"EMG REHAB DASHBOARD"`.
  - Navigation: `<NavLink to="/" end>` displaying `"Patients"` with active indicator styling.
  - Bottom: `"Log out"` button that invokes `logout()` from `useAuth()`.
  - Responsive behavior (< 700px width): Transitions into a compact horizontal strip at the top of the viewport (logo, Patients link, Log out button in one row).
- **Top Bar**:
  - Left: Application title `"EMG Rehab Dashboard"`.
  - Right: Bordered box showing `"Physiotherapist (ID <id>)"` using the authenticated user's ID from `useAuth().user` (the backend login response returns `{ role, user_id }` without a personal name, so role and ID are displayed directly without inventing a name).
- **Main Area**:
  - Displays the nested child page content rendered through React Router's `<Outlet />`.
- **Route Structure**:
  - `/login`: Public route rendering `LoginPage`.
  - `/`: Protected parent route wrapping `<ProtectedRoute><Layout /></ProtectedRoute>`.
    - `index`: Child route rendering `<PatientListPage />`.
  - `*`: Fallback route redirecting all unknown URLs to `/`.

### 4. Patient List Frame

- **Header Section**: Small uppercase category label `"PATIENTS"` above the main heading `"My Patients"`. On the right, a disabled button `"Add new patient"` with tooltip attribute `title="Available in a later stage"`.
- **Search Bar**: Accessible search bar with visible label `"Search"` and a disabled text input with placeholder `"Search by name or ID..."`.
- **Patient Table**: Table with columns `Patient`, `Last session`, `This week`, and `Status`. Displays a single row spanning all 4 columns with placeholder text `"No patients yet."`.
- **Diagnostic Panel**: The temporary API client demo panel remains beneath the patient table for low-level authentication verification.

### 5. Design Choices

| Choice | Classification | Notes |
|---|---|---|
| Patient List Page is the first page after login | from SDD | SDD section 1.2 (Usability): default landing view for physiotherapists after authentication |
| Patient List Page as a component of the Web Dashboard | from SDD | SDD section 3.2: core functional view displaying managed patients |
| Layout of the mockup (RAD section 3.4.4, Figure 7 (patient list mockup): sidebar with logo box, Patients, Log out; top bar; "My Patients", Search, "Add new patient", and table columns) | from RAD | RAD section 3.4.4, Figure 7 (patient list mockup) wireframe layout: desktop shell and patient list wireframe structure |
| Layout component with Outlet | my decision | Standard React Router pattern for persistent navigation shell across child routes |
| NavLink for navigation | my decision | Provides automatic active class toggling on matching routes |
| Plain CSS for layout and patient list | my decision | Modular, lightweight styles without external framework overhead or CDN links |
| Top bar showing role and ID | my decision | Accurately reflects backend JWT claims `{ role, user_id }` without inventing placeholder user names |
| Mobile horizontal strip under 700px | my decision | Adapts desktop sidebar into a responsive top bar to prevent horizontal overflow on smaller screens |
| Disabled controls for unimplemented features | my decision | Visual placeholders ("Add new patient", Search) clearly communicate upcoming roadmap features |
| Moving ProtectedRoute guard to wrap Layout | my decision | Protects all child routes within the shell while ensuring unauthorized users never see the layout shell |

### 6. What is NOT Done Yet

- Real patient data retrieval from backend API (PatientAPI service does not exist yet).
- Patient detail navigation, patient creation modal/page ("Add new patient").
- Search and filtering functionality on patient records.
- 30-minute automatic idle/inactivity logout timer.
- EMG session upload and chart visualizers.

### 7. How to Run and Test

Open two PowerShell terminals:

#### Terminal 1: Start Django Backend
```powershell
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

#### Terminal 2: Start React Frontend
```powershell
cd C:\Projects\emg-rehab-dashboard\web-dashboard
npm run dev
```

Open a web browser at `http://localhost:5173/` and test each scenario:

1. **Log in**:
   Log in with `dr_lina` and the test password.
   - Expected result: The sidebar, top bar, and "My Patients" page render. The top bar displays `"Physiotherapist (ID 1)"`.
2. **Active navigation link**:
   Inspect the "Patients" link in the sidebar.
   - Expected result: The "Patients" link has active styling (black background with white text).
3. **Disabled placeholder controls**:
   Inspect the "Add new patient" button and the Search input.
   - Expected result: Both controls are disabled. Hovering over "Add new patient" shows tooltip `"Available in a later stage"`.
4. **Log out in sidebar**:
   Click the "Log out" button at the bottom of the sidebar.
   - Expected result: Session is terminated and the browser automatically redirects to `http://localhost:5173/login`.
5. **Session persistence (F5)**:
   Log back in, then press `F5` to reload.
   - Expected result: The browser reloads and remains on the authenticated layout showing the patient list.
6. **Unknown route redirect**:
   Navigate to `http://localhost:5173/nonsense` while logged in.
   - Expected result: Automatically redirects to `http://localhost:5173/` inside the layout.
7. **Mobile responsiveness (375px)**:
   Open browser Developer Tools, toggle device toolbar, and set width to 375px (e.g. iPhone).
   - Expected result: The sidebar transitions to a top horizontal strip containing the logo, Patients link, and Log out button. No horizontal scrolling occurs on the page.
8. **Backend offline check**:
   Stop the backend in Terminal 1 (`Ctrl + C`) and press `F5` on `http://localhost:5173/`.
   - Expected result: Displays `"Cannot reach the server."` with a `"Try again"` button; the layout shell is not rendered because `ProtectedRoute` blocks access.


---

## Stage 7: Session Handler

### 1. Overview and Purpose

Stage 7 implements client-side session monitoring for the EMG Rehab web dashboard via `SessionHandler`. It tracks physical user activity to automatically log out idle users after a 30-minute inactivity threshold (SDD 3.6, RAD UC-02 *a), surfaces a calm explanatory notice on the login page, and performs background keep-alive checks to extend the rolling 30-minute refresh token window for actively working users.

### 2. Files Created or Changed

- `web-dashboard/src/config.js`: Created configuration module exporting `IDLE_MINUTES` (default 30) and `KEEPALIVE_MINUTES` (default 10) with support for Vite environment overrides.
- `web-dashboard/src/auth/SessionHandler.jsx`: Created headless session activity listener and timer monitor component.
- `web-dashboard/src/components/Layout.jsx`: Mounted `<SessionHandler />` within the authenticated dashboard layout shell.
- `web-dashboard/src/auth/AuthContext.jsx`: Added `notice` state, `clearNotice()`, reason handling in `logout()`, and notice dismissal on login.
- `web-dashboard/src/pages/LoginPage.jsx`: Added calm information notice box (`role="status"`) above the login form, dismissed on typing or re-submission.
- `web-dashboard/src/pages/LoginPage.css`: Added styling for `.login-notice-box` (neutral grey/blue wireframe style).
- `web-dashboard/src/pages/PatientListPage.jsx`: Added idle limit and keep-alive intervals to the diagnostic demo panel.

### 3. How the Timer Works

- **Activity Tracking**: A `useRef` holds `lastActivityRef` (`Date.now()`). Low-overhead passive event listeners (`mousemove`, `mousedown`, `click`, `keydown`, `scroll`, `touchstart`) update the timestamp on interaction without throttling.
- **Timestamp Delta Comparison**: A single `setInterval` executes every 1 second (1000 ms) and evaluates `Date.now() - lastActivityRef.current >= IDLE_MINUTES * 60 * 1000`. By comparing real wall-clock timestamps rather than counting down ticks, the timer remains accurate across laptop sleep, OS suspension, and background-tab browser throttling.
- **Execution Guard**: When the idle limit is exceeded, a `loggedOutRef` boolean flag ensures `logout("inactivity")` executes exactly once and clears the interval.
- **Lifecycle Cleanup**: React StrictMode double mounts and component unmounts properly remove all window listeners and clear the active interval.

### 4. Keep-Alive and Why It Is Needed

- **Refresh Token Lifetime**: The backend SimpleJWT refresh token has a 30-minute expiration from its last issuance/refresh. If an active physiotherapist remains on a single dashboard page reviewing records without dispatching API requests, the refresh token would expire after 30 minutes, resulting in an unexpected session termination upon their next action.
- **Conditional Ping**: Every `KEEPALIVE_MINUTES` (default 10 minutes), if the user was active since the previous ping (`lastActivityRef.current > lastPingRef.current`), `SessionHandler` calls `checkToken()`.
- **Automatic Interceptor Refresh**: `checkToken()` does not call `/api/auth/refresh/` directly. When the 15-minute access token expires, `apiClient`'s response interceptor intercepts the 401, issues `POST /api/auth/refresh/`, and receives a new rotated refresh token, resetting the 30-minute cookie expiry window. Errors on keep-alive calls are silently ignored without interrupting the user.

### 5. Inactivity Notice

- When `logout("inactivity")` is called, `AuthContext` assigns `notice = "You were logged out because of inactivity."` before transitioning `status` to `"unauthenticated"`.
- On the Login Page, the notice renders in a calm grey/blue informational banner (`role="status"`) above the form.
- The notice disappears as soon as the user begins typing in either input field, when the form is submitted, or when a normal manual logout occurs. If a login validation/authentication error occurs, the red error box takes precedence and the notice is hidden.

### 6. Configuration and Temporary Demo Overrides

- Defaults: `IDLE_MINUTES = 30`, `KEEPALIVE_MINUTES = 10`.
- For testing or live demonstrations, developers can override these intervals in PowerShell without modifying source files or creating `.env` files:
  ```powershell
  $env:VITE_IDLE_MINUTES="1"
  $env:VITE_KEEPALIVE_MINUTES="0.25"
  npm run dev
  ```
  *(Note: Setting environment variables in this manner affects only that specific PowerShell terminal session).*

### 7. Design Choices

| Choice | Classification | Notes |
|---|---|---|
| Session Handler logs user out after 30 minutes of inactivity, with timer restarting on user action | from SDD | SDD sections 3.2 and 3.6: Web Dashboard session handling and 30-minute idle timeout |
| On inactivity, tokens are cleared, refresh cookie is removed, and user returns to Login Page | from SDD | SDD section 3.7 (Normal Shutdown): clears authentication credentials and redirects |
| Dashboard asks for new access token when old one expires | from SDD | SDD 3.6 |
| Token refresh is done by the API Client interceptor, not by the Session Handler | my decision | SDD 3.6 says the Session Handler asks for the new token; the behavior is the same, only the code location differs. |
| Idle user returned to login screen | from RAD | RAD UC-02, alternative flow *a: automatic redirection to login upon inactivity |
| Activity event selection (mousemove, click, scroll, etc.) | my decision | Covers standard desktop and touch user interactions with passive listeners |
| 1-second interval with Date.now() timestamp comparison | my decision | Resilient against OS sleeping and background tab CPU throttling |
| Config module (`config.js`) and environment variable overrides | my decision | Allows dynamic configuration without code changes or file creation |
| Informational notice text and calm banner (`role="status"`) | my decision | Clearly distinguishes session timeout explanations from login credential errors |
| Keep-alive ping mechanism and 10-minute default interval | my decision | Proactively preserves valid refresh tokens for active users before the 30-minute hard cutoff |

### 8. What is NOT Done Yet

- Real patient data retrieval from backend API (PatientAPI service does not exist yet).
- Patient detail navigation, patient creation modal/page ("Add new patient").
- Search and filtering functionality on patient records.
- EMG session upload and chart visualizers.

### 9. How to Run and Test

Open two PowerShell terminals:

#### Terminal 1: Start Django Backend
```powershell
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

#### Terminal 2: Start React Frontend
```powershell
cd C:\Projects\emg-rehab-dashboard\web-dashboard
npm run dev
```

Execute the following test steps:

1. **Default Config Display**:
   With no environment variables set, start the frontend (`npm run dev`) and log in (`dr_lina`).
   - Expected result: The demo panel shows `"Idle limit: 30 minutes"` and `"Keep-alive ping: every 10 minutes"`.
2. **Inactivity Auto-Logout**:
   Stop Terminal 2 (`Ctrl + C`), set a 1-minute idle limit, and restart the dev server:
   ```powershell
   $env:VITE_IDLE_MINUTES="1"
   npm run dev
   ```
   Log in with `dr_lina` and do not touch the keyboard or mouse for 1 minute.
   - Expected result: After 60 seconds, you are automatically redirected to `http://localhost:5173/login`. The login card displays the calm blue/grey notice `"You were logged out because of inactivity."`, and Terminal 1 logs `POST /api/auth/logout/ 204`.
3. **Activity Timer Reset**:
   Log in again and continuously move the mouse or interact with the page for more than 1 minute.
   - Expected result: You stay logged in on the dashboard.
4. **Reload After Idle Logout (F5)**:
   After being logged out due to inactivity, press `F5`.
   - Expected result: You stay on `/login` (the session was cleared).
5. **Notice Dismissal on Typing**:
   While the inactivity notice is visible on `/login`, start typing in the Username or Password input.
   - Expected result: The notice disappears immediately.
6. **Manual Logout Check**:
   Log in, then click "Log out" in the sidebar.
   - Expected result: Redirects to `/login` without displaying any inactivity notice.
7. **Keep-Alive Verification**:
   Stop Terminal 2 (`Ctrl + C`), set a 15-second keep-alive and 5-minute idle limit, and restart:
   ```powershell
   $env:VITE_IDLE_MINUTES="5"
   $env:VITE_KEEPALIVE_MINUTES="0.25"
   npm run dev
   ```
   Log in and keep moving the mouse inside the dashboard.
   - Expected result: Terminal 1 logs `POST /api/auth/check/ 200` approximately every 15 seconds. Stop moving the mouse; no further check calls appear until the user interacts again.

Note: The `$env:` settings stay active in that PowerShell window until it is closed. To clear them, run: `Remove-Item Env:VITE_IDLE_MINUTES -ErrorAction SilentlyContinue` and `Remove-Item Env:VITE_KEEPALIVE_MINUTES -ErrorAction SilentlyContinue`. For a normal run, use a new PowerShell window.


---

## Stage 8: Cleanup

### 1. Overview and Purpose

Stage 8 completes the initial frontend setup by removing the temporary diagnostic demo panel and its associated helper handlers, states, and imports from `PatientListPage.jsx`. The core authentication infrastructure, route guards, shell layout, and session monitoring are retained as the permanent foundation for upcoming feature development.

### 2. What Was Removed and From Which Files

- **`web-dashboard/src/pages/PatientListPage.jsx`**:
  - Removed the temporary demo panel JSX block (`{/* TEMPORARY - remove later */}` and `<h3>API Client Demo Panel</h3>`).
  - Removed diagnostic action buttons: "Check token", "Refresh now", and "Logout".
  - Removed diagnostic state and handlers: `loading`, `lastData`, `lastStatus`, `lastError`, `resetOutput()`, `handleApiError()`, `handleCheckToken()`, `handleRefresh()`, `handleLogout()`.
  - Removed unused imports: `useState`, `useAuth`, `checkToken`, `refresh`, `getAccessToken`, `IDLE_MINUTES`, `KEEPALIVE_MINUTES`.
- **`web-dashboard/src/pages/PatientListPage.css`**:
  - Reviewed stylesheet; no demo panel styles existed in the CSS file (panel used inline styles). Retained all patient list table, header, and search styles.

### 3. What Was Kept and Why

- **Centralized API Client (`apiClient.js`)**: Kept because all upcoming feature pages (`PatientAPI`, `SessionAPI`) communicate with the Django backend through this instance with automatic Authorization header attachment and 401 token refresh.
- **Global Auth State (`AuthContext.jsx`)**: Kept because it manages user authentication status, role claims, and start-up session restoration across all dashboard routes.
- **Session Handler (`SessionHandler.jsx`)**: Kept because it enforces the 30-minute inactivity security requirement and keep-alive token refreshment while users work within the dashboard.
- **Patient List Frame (`PatientListPage.jsx`)**: Kept the breadcrumb label `"PATIENTS"`, title `"My Patients"`, disabled `"Add new patient"` button, disabled `"Search"` input, and empty table structure conforming to RAD section 3.4.4, Figure 7 (patient list mockup).

### 4. How to Check Remaining Behavior Without the Panel

1. **Login and Dashboard Access**:
   Navigate to `http://localhost:5173/login`, enter `dr_lina` and the test password, and submit.
   - Expected result: Redirects to `/` displaying the top bar (`Physiotherapist (ID 1)`), sidebar with active "Patients" link, and "My Patients" table.
2. **Session Persistence (F5)**:
   Press `F5` while on `http://localhost:5173/`.
   - Expected result: The dashboard reloads and remains on the authenticated layout.
3. **Manual Logout**:
   Click "Log out" at the bottom of the sidebar.
   - Expected result: The session is terminated and the browser immediately redirects to `/login`.
4. **Inactivity Logout**:
   In a **NEW** PowerShell window, start the frontend with a 15-second idle limit:
   ```powershell
   cd C:\Projects\emg-rehab-dashboard\web-dashboard
   $env:VITE_IDLE_MINUTES="0.25"
   npm run dev
   ```
   Log in, wait 15 seconds without touching the mouse or keyboard, and observe the screen.
   - Expected result: Automatically redirected to `/login` displaying the calm informational notice `"You were logged out because of inactivity."`. Terminal 1 logs `POST /api/auth/logout/ 204`. Close that PowerShell window when finished.

### 5. How to Check the Token with PowerShell

To directly test backend token verification without the demo panel, open a PowerShell terminal:

```powershell
# 1. Log in and obtain the access token (enter your test password in place of <password>)
$body = @{ username = "dr_lina"; password = "<password>"; role = "physiotherapist" } | ConvertTo-Json
$response = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/auth/login/" -Method Post -ContentType "application/json" -Body $body
$token = $response.access

# 2. Check the token with the protected check endpoint
$headers = @{ Authorization = "Bearer $token" }
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/auth/check/" -Method Post -Headers $headers
```

- Expected result: The check endpoint returns `{"valid": true, "user_id": 1, "role": "physiotherapist"}`.

### 6. Design Choices

| Choice | Classification | Notes |
|---|---|---|
| Removing the temporary demo panel in Stage 8 | my decision | Cleans diagnostic test UI before implementing production feature pages |
| Keeping the auth code, API client, and SessionHandler that the panel used | my decision | Permanent application infrastructure required by all real dashboard pages |

### 7. What is NOT Done Yet

- `PatientAPI` and `SessionAPI` client services.
- Real patient list data fetching and table rendering.
- "Add patient" creation modal and form validation.
- Patient Overview detail page with EMG session charts.
- Patient search and filtering logic.
- Displaying the physiotherapist's personal name in the top bar (currently returns only `user_id` and `role`; requires backend user profile enhancement).
- End-to-end Postman test collection for frontend integration flows.
