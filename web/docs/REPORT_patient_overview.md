# Patient Overview Report

## Summary

The Patient Overview page (`/patients/:id`) lets a physiotherapist inspect an assigned patient's profile (`name`, `age`, `target_muscle`), check any 3-day low-activity warning, filter recorded sessions by date range (`Europe/Istanbul`), view chronological line charts for score and peak force, and browse the formatted session history table.

### Final File List
- `web-dashboard/src/App.jsx`
- `web-dashboard/src/services/apiClient.js`
- `web-dashboard/src/pages/PatientListPage.jsx`, `PatientListPage.css`
- `web-dashboard/src/components/Layout.jsx`
- `web-dashboard/src/pages/PatientOverviewPage.jsx`, `PatientOverviewPage.css`
- `web-dashboard/src/components/SessionTable.jsx`, `SessionTable.css`
- `web-dashboard/src/components/SessionCharts.jsx`, `SessionCharts.css`
- `web-dashboard/src/utils/sessionFormat.js`
- `web-dashboard/package.json`, `web-dashboard/package-lock.json`
- `docs/REPORT_patient_overview.md`

### RAD UC-07 Mapping

| Requirement (`RAD UC-07`) | What Was Built |
|---|---|
| Session history with dates, durations, and status | `SessionTable.jsx` + `sessionFormat.js` (`Europe/Istanbul` date/time, duration, score, peak force `%`, text status badge). |
| Charts of peak force and score over time | Lazy-loaded `SessionCharts.jsx` (Recharts) plotting chronological score and peak force (`0–100%`). |
| Date range filter | `From` / `To` date inputs with `Apply` and `Clear` buttons reloading `GET /api/patients/<id>/sessions/` with `from` and `to`. |
| ALT 4a empty text | `"No sessions have been recorded yet"` when unfiltered, and `"No sessions in this date range"` when filtered. |
| ALT 4b low activity highlight | Amber `role="status"` warning banner driven by the backend's `low_activity` flag (with `last_session` date when present). |

### Known Limits
- No automated frontend tests exist in this project.
- Test data in the local database is artificial (for example repeated sessions and a score of 1,250).
- The chart X axis uses one point per session.

---

## Stage 1: Page, patient details, and load sessions

### 1. What Was Built

- **API client (`web-dashboard/src/services/apiClient.js`)**: Added `getPatient(id)` (`GET /api/patients/<id>/`, returning `response.data.patient`) and `getPatientSessions(id, params)` (`GET /api/patients/<id>/sessions/`, returning `response.data.sessions`), reusing the shared `apiClient` axios instance and JWT refresh/network error interceptor.
- **Route (`web-dashboard/src/App.jsx`)**: Registered `patients/:id` inside the `ProtectedRoute` + `Layout` route tree, rendering `PatientOverviewPage`.
- **Patient List links (`web-dashboard/src/pages/PatientListPage.jsx`, `PatientListPage.css`)**: Wrapped each patient's name and username in a React Router `<Link to="/patients/<id>">` so both mouse and keyboard users can open a patient's overview page.
- **Patient Overview page (`web-dashboard/src/pages/PatientOverviewPage.jsx`, `PatientOverviewPage.css`)**:
  - Loads patient details and sessions in parallel with `Promise.all([getPatient(id), getPatientSessions(id)])` inside `useEffect`, using a `cancelled` flag in cleanup to ignore late responses on unmount or `id` change.
  - Displays a `"Back to patients"` link, the patient's `name`, `age`, and `target_muscle`, and `"Sessions loaded: N"`.
  - Handles `"loading"`, `"not_found"` (`404` -> `"Patient not found"` with the back link), and `"error"` (network or server error with `"Try again"`).

---

### 2. Verification

- `npm run build` inside `web-dashboard/`: passed (`✓ 100 modules transformed`, `✓ built in 401ms`).
- `npm run lint`: not configured in `web-dashboard/package.json` (`scripts` defines `dev`, `build`, `preview` only).

---

### 3. Files Changed / Created

- `web-dashboard/src/services/apiClient.js` (modified)
- `web-dashboard/src/App.jsx` (modified)
- `web-dashboard/src/pages/PatientListPage.jsx` (modified)
- `web-dashboard/src/pages/PatientListPage.css` (modified)
- `web-dashboard/src/pages/PatientOverviewPage.jsx` (new)
- `web-dashboard/src/pages/PatientOverviewPage.css` (new)
- `docs/REPORT_patient_overview.md` (new)

---

### 4. Design Choices

| Decision | Source | Notes |
|---|---|---|
| Load patient details and sessions in parallel with `Promise.all` and `cancelled` cleanup in `useEffect` | my decision | Prevents waterfall requests and ignores stale responses on navigation or `id` changes. |
| URL-encode `id` with `encodeURIComponent(id)` in `getPatient` and `getPatientSessions` | my decision | Safely passes arbitrary route params (including non-numeric IDs) to the backend's uniform `404` handler. |
| Treat any `404` response uniformly as `"Patient not found"` without distinguishing missing, foreign, or non-numeric IDs | my decision | Matches `PatientDetailView` and `PatientSessionHistoryView` backend responses. |
| Use `<Link to="/patients/<id>">` on the patient name cell in `PatientListPage.jsx` | my decision | Provides native keyboard (`Tab`/`Enter`) and link accessibility without changing table column structure. |
| Reuse plain CSS card/banner styling matching `PatientListPage` | my decision | Keeps visual consistency across dashboard pages without adding external UI libraries. |


---

## Stage 2: Sessions table

### 1. What Was Built

- **Formatting helpers (`web-dashboard/src/utils/sessionFormat.js`)**:
  - `formatSessionDateTime`: formats `date_time` as `dd/mm/yyyy, HH:MM` in `Europe/Istanbul`.
  - `formatDuration`: formats `duration_seconds` as `"12 min 30 s"` (`"45 s"` when under 60 seconds).
  - `formatPeakForce`: converts `peak_force` (`0..1`) to a whole percentage (e.g. `0.82` -> `"82%"`).
  - `formatScore`: formats `score` with thousands separators.
  - `formatSessionStatus`: maps `"completed"` -> `"Completed"` and `"stopped_early"` -> `"Stopped early"`.
- **Sessions table (`web-dashboard/src/components/SessionTable.jsx`, `SessionTable.css`)**:
  - Renders a semantic `<table>` with a visually hidden `<caption>`, `<th scope="col">` headers (`Date and time`, `Duration`, `Score`, `Peak force`, `Status`), and an `overflow-x: auto` wrapper for narrow screens.
  - Preserves the newest-first order returned by the backend and renders status as readable text inside a pill badge.
  - Shows `"No sessions have been recorded yet"` (without a table) when the list is empty.
- **Overview integration (`web-dashboard/src/pages/PatientOverviewPage.jsx`, `PatientOverviewPage.css`)**:
  - Requests `limit: 500` when calling `getPatientSessions(id, { limit: 500 })`.
  - Replaced `"Sessions loaded: N"` with a `"Session history"` section rendering `<SessionTable sessions={sessions} />`, while keeping Stage 1 loading, error (`"Try again"`), and `"Patient not found"` states intact.

---

### 2. Verification

- `npm run build` inside `web-dashboard/`: passed (`✓ 103 modules transformed`, `✓ built in 249ms`).

---

### 3. Files Changed / Created

- `web-dashboard/src/utils/sessionFormat.js` (new)
- `web-dashboard/src/components/SessionTable.jsx` (new)
- `web-dashboard/src/components/SessionTable.css` (new)
- `web-dashboard/src/pages/PatientOverviewPage.jsx` (modified)
- `web-dashboard/src/pages/PatientOverviewPage.css` (modified)
- `docs/REPORT_patient_overview.md` (updated with Stage 2)

---

### 4. Design Choices

| Decision | Source | Notes |
|---|---|---|
| Session history view with dates, durations, status, and empty-state text `"No sessions have been recorded yet"` | from RAD | RAD UC-07. |
| Request `limit: 500` when loading patient sessions | my decision | Uses the backend's maximum page size so up to 500 recent sessions load without pagination. |
| Format `date_time` in `Europe/Istanbul` (`dd/mm/yyyy, HH:MM`) and extract pure formatters into `sessionFormat.js` | my decision | Matches backend Istanbul day boundaries and keeps `SessionTable` concise. |
| Format duration (`"12 min 30 s"` / `"45 s"`), peak force (`0..1` -> `%`), score (thousands separator), and status pills with text | my decision | Improves readability and ensures status never relies on colour alone. |
| Wrap table in `overflow-x: auto` with visually hidden `<caption>` and `<th scope="col">` | my decision | Ensures keyboard/screen-reader accessibility and clean horizontal scrolling on narrow viewports. |


---

## Stage 3: Date range filter

### 1. What Was Built

- **Filter bar (`web-dashboard/src/pages/PatientOverviewPage.jsx`, `PatientOverviewPage.css`)**:
  - Added a responsive (`flex-wrap: wrap`) filter bar above the sessions table in `"Session history"` with labelled `"From"` and `"To"` `<input type="date">` fields, an `"Apply"` button, and a `"Clear"` button.
  - Separated draft input state (`fromInput`, `toInput`) from applied filter state (`appliedFilter`) so typing never triggers network requests.
  - Added client-side validation before sending: when both dates are entered and `From` is after `To`, blocks the request and displays `"From date must be before or equal to To date"` (`role="alert"`).
- **Partial reload & table-area states**:
  - `"Apply"` reloads only sessions (`getPatientSessions(id, { from, to, limit: 500 })`), omitting empty date parameters to support one-sided ranges.
  - `"Clear"` resets inputs and applied filter and reloads sessions with `{ limit: 500 }`.
  - Uses `sessionsRequestRef` and `activePatientIdRef` to ignore stale responses if a newer request starts or the patient ID changes.
  - Keeps the patient card visible during table reloads (`"Loading sessions..."`) and shows table-area errors with a `"Try again"` button without replacing the whole page.
  - Keeps the filtered `sessions` array in `PatientOverviewPage` state for upcoming chart stages.
- **Empty-state message (`web-dashboard/src/components/SessionTable.jsx`)**:
  - Added an `emptyMessage` prop so empty results show `"No sessions in this date range"` when a filter is applied and `"No sessions have been recorded yet"` when unfiltered.

---

### 2. Verification

- `npm run build` inside `web-dashboard/`: passed (`✓ 103 modules transformed`, `✓ built in 335ms`).

---

### 3. Files Changed

- `web-dashboard/src/pages/PatientOverviewPage.jsx` (modified)
- `web-dashboard/src/pages/PatientOverviewPage.css` (modified)
- `web-dashboard/src/components/SessionTable.jsx` (modified)
- `docs/REPORT_patient_overview.md` (updated with Stage 3)

---

### 4. Design Choices

| Decision | Source | Notes |
|---|---|---|
| Date-range filter for patient session history | from RAD | RAD UC-07. |
| Separate draft inputs from applied filter state and reload only sessions on Apply/Clear | my decision | Avoids redundant patient-detail requests and prevents requests on every input change. |
| Validate `fromInput > toInput` in the browser before calling the API | my decision | Gives immediate `role="alert"` feedback without an unnecessary round trip. |
| Use `sessionsRequestRef` + `activePatientIdRef` and table-area loading/error states | my decision | Prevents race conditions on rapid Apply/Clear clicks and keeps the patient card visible. |
| Distinguish `"No sessions in this date range"` vs `"No sessions have been recorded yet"` via `emptyMessage` prop | my decision | Clarifies whether no sessions exist at all or none matched the active filter. |


---

## Stage 4: Charts of score and peak force over time

### 1. What Was Built

- **Recharts dependency (`web-dashboard/package.json`, `package-lock.json`)**: Installed `recharts` (`^3.11.3`).
- **Date formatter (`web-dashboard/src/utils/sessionFormat.js`)**: Added `formatSessionDate` (`dd/mm/yyyy` in `Europe/Istanbul`) for chart X-axis ticks.
- **Session charts component (`web-dashboard/src/components/SessionCharts.jsx`, `SessionCharts.css`)**:
  - Renders two `ResponsiveContainer` (`width="100%"`, `height={260}`) line charts side by side on wide screens and stacked on narrow screens (`<= 768px`):
    - `"Score over time"` (`y = score`, deep blue `#1a4f8a`, Y-axis `"Score (points)"`)
    - `"Peak force over time"` (`y = peak_force * 100`, fixed domain `0..100`, unit `%`, deep green `#1e6b3a`, Y-axis `"Peak force (%)"`)
  - Sorts a shallow copy of `sessions` ascending by `date_time` without mutating the newest-first table array.
  - Displays visible titles, axis labels with units, point dots, custom tooltips with `Europe/Istanbul` date/time and value, and `role="img"` + `aria-label` on each chart card.
  - Returns `null` when `sessions` is empty.
- **Lazy loading in overview (`web-dashboard/src/pages/PatientOverviewPage.jsx`)**: Loaded `SessionCharts` with `React.lazy` and `Suspense` (`"Loading charts..."`) between the filter bar and `SessionTable`.

---

### 2. Verification & Build Sizes

- `npm run build` inside `web-dashboard/`: passed (`✓ 706 modules transformed`, `✓ built in 461ms`).
- **Main JS file (`dist/assets/index-CFbR2anh.js`)**: `351.76 kB` (`gzip: 112.46 kB`).
- **Chart chunk (`dist/assets/SessionCharts-CQtmEP7C.js`)**: `414.26 kB` (`gzip: 117.46 kB`).

---

### 3. Files Changed / Created

- `web-dashboard/package.json`, `package-lock.json`
- `web-dashboard/src/utils/sessionFormat.js`
- `web-dashboard/src/components/SessionCharts.jsx`, `SessionCharts.css`
- `web-dashboard/src/pages/PatientOverviewPage.jsx`
- `docs/REPORT_patient_overview.md`

---

### 4. Design Choices

| Decision | Source | Notes |
|---|---|---|
| Charts of peak force and score over time | from RAD | RAD UC-07. |
| Use Recharts (`^3.11.3`) for responsive SVG line charts | my decision | Integrates with React 19 and supports custom tooltips, dots, and fixed domains. |
| Lazy-load `SessionCharts` with `React.lazy` and `Suspense` | my decision | Keeps the chart chunk out of the initial bundle. |
| Sort a shallow copy ascending by `date_time` for charts while keeping the table newest-first | my decision | Shows chronological progression left-to-right without mutating table order. |
| Plot `peak_force * 100` on `[0, 100]` `%`, use `#1a4f8a` / `#1e6b3a`, and add `role="img"` + `aria-label` | my decision | Accessible summaries without relying on colour alone. |

---

## Stage 5: Low-activity warning

### 1. What Was Built

- **Backend field verification (Step A)**: Confirmed `GET /api/patients/<id>/` (`_serialize_assignment` in `backend-service/patients/services.py`) already returns `low_activity` (boolean), `last_session` (ISO timestamp in `Europe/Istanbul` or `null`), `sessions_this_week`, `sessions_per_week`, and `status`.
- **Low-activity warning banner (`web-dashboard/src/pages/PatientOverviewPage.jsx`, `PatientOverviewPage.css`)**:
  - When `patient.low_activity === true`, renders an amber warning banner (`role="status"`) between the patient card and the `"Session history"` section.
  - Displays the `⚠` icon (`aria-hidden="true"`) and text `"Low activity: no session in the last 3 days"`, appending `(Last session: <dd/mm/yyyy>)` via `formatDate(patient.last_session)` when `patient.last_session` is present.
  - When `patient.low_activity` is `false`, nothing is rendered. For patients with no sessions (`last_session: null`), the banner relies strictly on the backend's `low_activity` flag.

---

### 2. Verification

- `npm run build` inside `web-dashboard/`: passed (`✓ 706 modules transformed`, `✓ built in 457ms`).

---

### 3. Files Changed

- `web-dashboard/src/pages/PatientOverviewPage.jsx` (modified)
- `web-dashboard/src/pages/PatientOverviewPage.css` (modified)
- `docs/REPORT_patient_overview.md` (updated with Stage 5)

---

### 4. Design Choices

| Decision | Source | Notes |
|---|---|---|
| Highlight low activity after 3 days without a session | from RAD | RAD UC-07, ALT 4b. |
| Use the backend's `low_activity` boolean directly instead of recalculating in the browser | my decision | Keeps `progress/calculations.py` (`Europe/Istanbul` 3-day window and `assigned_at` fallback) as the single source of truth. |
| Reuse the amber colour palette, `⚠` icon, and `role="status"` banner pattern from `PatientListPage` | my decision | Keeps visual consistency and avoids relying on colour alone. |
| Append `formatDate(patient.last_session)` only when `patient.last_session` is non-null | my decision | Gives extra context when a prior session exists without inventing text when `last_session` is `null`. |



---

## Stage 6: Polish

### 1. What Was Built

- **Chart X-axis ticks (`web-dashboard/src/components/SessionCharts.jsx`)**:
  - Computed `tickIndices` so at most one tick is emitted per distinct consecutive date (never repeating the same date label in a row) and thinned to at most `5` ticks across the chart.
  - Added `interval="preserveStartEnd"`, `minTickGap={24}`, `padding={{ left: 12, right: 16 }}`, and `margin={{ top: 10, right: 28, left: 10, bottom: 26 }}` so labels do not overlap or clip at the right edge on desktop or `375px` mobile widths.
- **Sidebar active state (`web-dashboard/src/components/Layout.jsx`)**:
  - Added `useMatch("/patients/:id")` (excluding `"new"`) alongside `NavLink`'s `isActive` so `"Patients"` stays active on `/patients/:id` without affecting other routes.
- **Keyboard focus & `375px` mobile layout (`web-dashboard/src/pages/PatientOverviewPage.css`)**:
  - Added visible `:focus-visible` outlines (`2px solid #111111`) on `"Back to patients"`, `"Try again"`, `"Apply"`, `"Clear"`, and the `From` / `To` date inputs.
  - Made `.session-filter-field` flexible (`min-width: 0; flex: 1 1 130px;`) with full-width `box-sizing: border-box` inputs and `flex-wrap: wrap` on `.overview-error-banner` so the page never scrolls sideways at `375px`.

---

### 2. Verification

- `npm run build` inside `web-dashboard/`: passed (`✓ 706 modules transformed`, `✓ built in 473ms`; `index-r2mYjblb.js` `352.27 kB`, `SessionCharts-Cjge01kS.js` `414.64 kB`).

---

### 3. Files Changed

- `web-dashboard/src/components/SessionCharts.jsx` (modified)
- `web-dashboard/src/components/Layout.jsx` (modified)
- `web-dashboard/src/pages/PatientOverviewPage.css` (modified)
- `docs/REPORT_patient_overview.md` (updated with Summary, Stage 4 restoration, and Stage 6)

---

### 4. Design Choices

| Decision | Source | Notes |
|---|---|---|
| Deduplicate consecutive X-axis date ticks and cap at 5 ticks with right padding | my decision | Prevents repeated same-day dates, overlapping labels, and right-edge clipping at 375px. |
| Keep `"Patients"` sidebar `NavLink` active on `/patients/:id` using `useMatch` (excluding `"new"`) | my decision | Preserves navigation context when viewing a patient's overview. |
| Add `:focus-visible` outlines and `flex` wrapping on filter fields and error banners | my decision | Ensures clear keyboard focus order and zero horizontal page scroll at 375px. |

### 5. Follow-up Fix (Chart X-axis Labels)

- **Cause**: Passing `interval="preserveStartEnd"` with numeric `index` ticks caused Recharts to drop the first/last labels and misplace ticks when many sessions existed.
- **Fix (my decision)**: Switched `XAxis` to `type="category"` with a unique string `xKey` (`String(index)`) per point and `interval={0}` so every tick binds to its exact point. Always labels the first and last sessions, adds up to 3 evenly spaced middle ticks (1 on narrow `<= 520px` screens) while skipping duplicate consecutive dates, and adds side padding so labels do not clip or overlap at `375px`.
