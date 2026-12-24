# Frontend Patients Report

## Summary

This card builds the physiotherapist's patient screens in the web dashboard: the patient list, the add patient form, and the one-time credentials screen. It is built in six stages, and this report describes each stage with its tests and design choices.

### What the card delivers

- A real patient list loaded from the backend, with loading, empty, error and ready states (Stage 1).
- Status badges with a symbol and text, and a low-activity warning with a highlighted row (Stage 2).
- A search box that filters the loaded list by name or username (Stage 3).
- An add patient form with browser validation and clear error messages (Stage 4).
- A duplicate warning with "Open existing record" and "Create anyway" (Stage 5).
- A one-time credentials screen with Show/Hide, Copy and a leave warning (Stage 6).

### Routes and API

| Page or route | What it does | API Client function | Backend endpoint |
|---|---|---|---|
| `/` (Patient List Page) | Shows the physiotherapist's patients, search, badges, highlight | `listPatients()` | `GET /api/patients/` |
| `/patients/new` (Add Patient Page) | Registers a patient, shows the duplicate warning and the credentials | `createPatient(data)` | `POST /api/patients/` |

### Stages

| Stage | What it adds |
|---|---|
| 1 | Real patient list with four states and the Refresh button |
| 2 | Status badges, low-activity warning, legend |
| 3 | Search by name or username |
| 4 | Add patient form and validation |
| 5 | Duplicate warning and the highlighted existing record |
| 6 | Credentials screen with Show/Hide, Copy and the leave warning |

### Rules in one place

- Pages call only the API Client and never use `axios` or `fetch` directly (SDD 3.2).
- No page or component uses `localStorage` or `sessionStorage`.
- The password is kept in component memory only, is shown once and is cleared when the user leaves.
- The dashboard sends `confirm_new` only when the user clicks "Create anyway".
- The order of the list comes from the server; the browser does not sort it.
- Browser validation mirrors the server rules, and the server is the final check.

### Known limits of the whole card

- Sidebar links and the browser Back button do not warn about an uncopied password. Only the "Back to patient list" button and closing or reloading the tab do (Stage 6).
- Search covers only the loaded list, does not remove accents, and lower-casing can differ for some Turkish letters (Stage 3).
- The 3-day low-activity window is calendar based, and a new patient is not flagged for the first 3 days (Stage 2).
- At phone width, the Status column is reached by swiping the table sideways (Stage 2).
- "Open existing record" goes back to the list because there is no patient details page yet (Stage 5).
- The clipboard can be blocked by the browser or on a non-secure address, so "Copy" may fail (Stage 6).
- The credentials cannot be shown again after the user leaves, by design (Stage 6).

### SDD and RAD requirements covered

| Requirement | Source | Stage |
|---|---|---|
| The page calls the API Client, shows a loading state, then the data | SDD 3.6 | 1 |
| The API Client is the only component that talks to the backend | SDD 3.2 | 1 to 6 |
| Error message with a retry when the backend cannot be reached | SDD 3.7, Table 3 | 1, 4 |
| The list comes from `getPatientList` | SDD section 4 | 1 |
| Columns Patient, Last session, This week, Status | RAD 3.4.4, Figure 7 | 1 |
| Status names On track, Behind, Complete | RAD 3.4.4, Figure 7 | 2 |
| A patient who has not played for 3 days is highlighted | RAD UC-07, ALT 4b | 2 |
| A search box on the patient list | RAD 3.4.4, Figure 7 | 3 |
| The add patient form with its fields and buttons | RAD 3.4.4, Figure 8; UC-01 | 4 |
| An empty or invalid field shows an error and saves nothing | RAD UC-01, ALT 3a | 4 |
| A patient who already exists is warned about, with the option to open the record | RAD UC-01, ALT 4a; Figure 3 | 5 |
| The credentials screen with Copy and "Back to patient list" | RAD 3.4.4, Figure 9; UC-01, step 5 | 6 |
| Credentials are shown once, at creation only | SDD 3.5, Table 1 | 4, 6 |

### How the report is organized

Stages 1 to 6 follow in order. Each stage has its own test list and a design choices table, marked "from SDD", "from RAD" or "my decision". Stage 7 below closes the report.

---

## Stage 1: Real patient list

This stage connects the "My Patients" page to the backend `GET /api/patients/` endpoint and displays the logged-in physiotherapist's patient list.

---

### 1. Files Created or Changed

#### Created Files:
- `web-dashboard/src/utils/patientFormat.js`: Helper functions `formatDate` and `statusLabel`.

#### Changed Files:
- `web-dashboard/src/services/apiClient.js`: Added and exported `listPatients()`.
- `web-dashboard/src/pages/PatientListPage.jsx`: Replaced the static placeholder with real data loading, loading/empty/error/ready states, a "Refresh" button, and table rows.
- `web-dashboard/src/pages/PatientListPage.css`: Added styles for the Refresh button, error banner, retry button, patient name/username cells, and responsive table scrolling.

---

### 2. How the List Loads and the Four States

`PatientListPage` calls `listPatients()` from `apiClient.js` when the component mounts (`useEffect`), when the user clicks "Refresh", and when the user clicks "Try again". A `useRef` request counter ignores stale responses (including React `StrictMode` double-mounts), and a mounted-state ref prevents updates after unmount. The server already sorts the list, so the browser renders it in the received order.

| State | Condition | What the user sees |
|---|---|---|
| Loading | `status === "loading"` | One table row (`role="status"`) spanning all 4 columns with the exact text `"Loading patients..."`. |
| Empty | `status === "ready"` and `patients.length === 0` | One table row spanning all 4 columns with the exact text `"No patients yet."`. |
| Error | `status === "error"` | A banner above the table (`role="alert"`) showing `"Cannot reach the server."` (when `error.isNetworkError` is true) or `"Could not load patients."`, plus a `"Try again"` button. The table frame stays visible. |
| Ready | `status === "ready"` and `patients.length > 0` | One row per patient in the order returned by the backend. |

---

### 3. Column Table

| Column | What it shows | Source field(s) |
|---|---|---|
| `Patient` | Patient's full name, with the username underneath in small grey text. | `name`, `username` |
| `Last session` | Date formatted as `dd/mm/yyyy`, or `"No sessions yet"` when `null`. | `last_session` |
| `This week` | Completed sessions out of weekly target, formatted as `"<done> / <planned>"`. Only completed sessions count; a session that was stopped early is not counted (the backend rule from PatientAPI Stage 5). | `sessions_this_week`, `sessions_per_week` |
| `Status` | Plain display label (`"Complete"`, `"On track"`, or `"Behind"`). | `status` |

---

### 4. Date Rule and Status Names

- **Date rule**: `formatDate()` formats `last_session` using `Intl.DateTimeFormat("en-GB", { day: "2-digit", month: "2-digit", year: "numeric", timeZone: "Europe/Istanbul" })` so dates always appear as `dd/mm/yyyy` in Istanbul time. When `last_session` is `null`, it returns `"No sessions yet"`.
- **Status names**: `statusLabel()` maps `"complete"` to `"Complete"`, `"on_track"` to `"On track"`, and `"behind"` to `"Behind"`. Any other value is shown as received.

---

### 5. How to Run and Test It

#### Commands to run (PowerShell):
1. Build check inside `C:\Projects\emg-rehab-dashboard\web-dashboard`:
   ```powershell
   cd C:\Projects\emg-rehab-dashboard\web-dashboard
   npm run build
   ```
2. Start backend inside `C:\Projects\emg-rehab-dashboard\backend-service`:
   ```powershell
   cd C:\Projects\emg-rehab-dashboard\backend-service
   .\venv\Scripts\Activate.ps1
   python manage.py runserver
   ```
3. Start frontend inside `C:\Projects\emg-rehab-dashboard\web-dashboard`:
   ```powershell
   cd C:\Projects\emg-rehab-dashboard\web-dashboard
   npm run dev
   ```

#### Manual test steps and expected results:
- **(a)** Start the backend and the frontend, then log in as a physiotherapist who has patients: the table shows one row per patient in the exact order sent by the server, with the columns `Patient`, `Last session`, `This week`, and `Status`.
- **(b)** Check a patient with sessions and a patient without sessions: the patient with sessions shows a `dd/mm/yyyy` date and `"<done> / <planned>"`; the patient without sessions shows `"No sessions yet"` and `"0 / <planned>"`.
- **(c)** Click **Refresh**: the table reloads the list from the backend.
- **(d)** While logged in, stop the backend and click **Refresh**: `"Cannot reach the server."` and `"Try again"` appear above the table, and the table frame stays visible. Start the backend again and click **Try again**: the patient list returns.
- **(e)** Log in as a physiotherapist without patients (for example a new test account): the table shows `"No patients yet."`.
- **(f)** Verify navigation and session management: the sidebar, top bar, **Log out** button, and the 30-minute idle logout continue to work normally.
- **(g)** Resize the browser to 375px phone width: there is no horizontal scroll on the page itself (any horizontal scroll is contained inside the table wrapper).

---

### 6. What is NOT Done Yet

- Low-activity warning and status colours (stage 2).
- Patient search (stage 3).
- Add new patient form (stages 4 to 6).
- Duplicate patient warning.
- One-time credentials screen.
- Patient details page.
- A way to see why a patient has fewer completed sessions than expected (the sessions list belongs to SessionAPI and the patient overview page).

---

### 7. Design Choices

| Decision | Source | Justification |
|---|---|---|
| The page calls the API Client, shows a loading state, and then shows the data | from SDD | SDD section 3.6 Web Dashboard flow. |
| The API Client is the only component that talks to the backend | from SDD | SDD section 3.2 architectural boundary. |
| The Patient List Page is a component of the Web Dashboard and the first page after login | from SDD | SDD sections 1.2 and 3.2. |
| An error message with a retry button is shown when the backend cannot be reached | from SDD | SDD section 3.7, Table 3 error handling. |
| The list comes from the `getPatientList` service | from SDD | SDD section 4 PatientAPI. |
| The columns `Patient`, `Last session`, `This week`, and `Status` and the status names | from RAD | RAD section 3.4.4, Figure 7 patient list mockup. |
| The date format `dd/mm/yyyy` and the `"2 / 3"` style | from RAD | RAD section 3.4.4, Figure 7. |
| The physiotherapist sees the assigned patients with last session date and sessions this week | from RAD | RAD UC-07, step 2. |
| An empty list when there are no assigned patients | from RAD | RAD UC-07, ALT 2a (the link to add a patient comes in a later stage). |
| Adding a "Refresh" button next to "Add new patient" | my decision | Gives physiotherapists a manual way to reload the list without refreshing the whole browser tab. |
| Showing the `username` in small grey text under the patient's name | my decision | Helps distinguish patients with similar names without adding an extra column. |
| Showing `"No sessions yet"` when `last_session` is `null` | my decision | Clearer for clinicians than a blank cell or `"null"`. |
| Formatting dates in `Europe/Istanbul` (`Intl.DateTimeFormat` with `en-GB`) | my decision | Matches the backend's fixed project time zone and guarantees `dd/mm/yyyy` formatting. |
| Not sorting the list in the browser | my decision | Preserves the server's case-insensitive alphabetical ordering. |
| Using a `useRef` request counter and mounted ref to guard against stale responses | my decision | Prevents race conditions from rapid Refresh clicks and React `StrictMode` double-effects. |
| Exact error texts (`"Cannot reach the server."` / `"Could not load patients."`) | my decision | Distinguishes network outages from other API failures cleanly. |
| Placing `formatDate` and `statusLabel` in `src/utils/patientFormat.js` | my decision | Keeps `PatientListPage.jsx` concise and formatting logic reusable. |

---

## Stage 2: Status badges and low-activity warning

This stage adds accessible status badges and the low-activity warning to the "My Patients" table (RAD UC-07 ALT 4b).

---

### 1. Files Created or Changed

#### Created Files:
- `web-dashboard/src/components/StatusBadge.jsx`: Renders a status badge with a decorative symbol (`aria-hidden="true"`) and the display text from `statusLabel()`.
- `web-dashboard/src/components/StatusBadge.css`: Badge styles and the colour scheme for each status.

#### Changed Files:
- `web-dashboard/src/pages/PatientListPage.jsx`: Uses `<StatusBadge status={patient.status} />`, shows the low-activity line when `patient.low_activity === true`, applies the `patient-row--low-activity` class to matching rows, and shows a legend line under the table when the list is ready and not empty.
- `web-dashboard/src/pages/PatientListPage.css`: Added the styles for the highlighted row, the warning line, the screen-reader-only text and the legend.

---

### 2. Status Badges

Every badge pairs a decorative symbol (inside `<span aria-hidden="true">`) with visible text, so colour is never the only signal:

| Backend `status` | Symbol | Visible Text | Colours |
|---|---|---|---|
| `complete` | `✓` | `Complete` | Text `#1e6b3a`, background `#e6f4ea`, border `#9bc9a8` |
| `on_track` | `→` | `On track` | Text `#1a4f8a`, background `#e7f0fb`, border `#9db9dd` |
| `behind` | `!` | `Behind` | Text `#8a4b00`, background `#fff0dc`, border `#e2b97a` |
| Any other value | None | Value as received | Text `#444444`, background `#eeeeee`, border `#cccccc` |

---

### 3. Low-Activity Warning

- Shown only when `patient.low_activity === true` (strict check; `null`, `undefined` or `false` show nothing).
- Displays `⚠ Low activity` (the `⚠` in an `aria-hidden="true"` span) under the status badge, in dark amber (`#7a5200`).
- The line has `title="No session in the last 3 days."` for mouse users, and a screen-reader-only span (`.sr-only`) with the same sentence for touch and screen reader users.
- The table row gets `.patient-row--low-activity` (background `#fff8e1` and a 4px left border `#e0a100`).
- The warning is separate from the status, because the backend keeps `status` and `low_activity` as two independent fields. A patient can be "On track" this week and still have no session for days.

---

### 4. Legend

When the list is ready and not empty, a small grey line under the table says: "Status shows the progress of the current week (Monday to Sunday). Low activity means no session in the last 3 days." It is not shown while loading, on an error, or for an empty list.

---

### 5. How to Run and Test It

1. Build check inside `C:\Projects\emg-rehab-dashboard\web-dashboard`:
   ```powershell
   cd C:\Projects\emg-rehab-dashboard\web-dashboard
   npm run build
   ```
2. Start the backend and the frontend (same commands as Stage 1), log in as a physiotherapist who has patients, and check:
   - **(a)** Every status is a badge with a symbol and text: Complete (green, `✓`), On track (blue, `→`), Behind (orange, `!`).
   - **(b)** Only a patient with `low_activity: true` shows `⚠ Low activity` under the badge, with a light amber row and a left border. Other rows are normal.
   - **(c)** Hover over `⚠ Low activity`: the tooltip "No session in the last 3 days." appears.
   - **(d)** In the browser dev tools (Rendering tab, Emulate vision deficiencies, Achromatopsia), the badges can still be told apart by symbol and text.
   - **(e)** In the Django admin, add a completed session today for the low-activity patient, then click **Refresh**: the warning and the highlight disappear.
   - **(f)** The loading, empty and error states, **Refresh**, **Log out** and the idle logout still work.
   - **(g)** At phone width (375px), the page has no horizontal scroll.
   - **(h)** The legend line shows under the table when there are patients, and does not show when the list is empty.

---

### 6. Known Limits

- The backend's 3-day window uses calendar days (today and the two days before), so "last 3 days" in the tooltip and the legend is a simplification.
- A new patient with no sessions is not flagged for the first 3 days after assignment (backend rule from PatientAPI Stage 5).
- The status colours are fixed in the CSS.
- The tooltip from the `title` attribute does not show on touch screens, which is why the hidden text is also there.
- At phone width (375px), the Status column is outside the visible part of the table, and the user swipes the table sideways to see it. The page itself does not scroll.

---

### 7. What is NOT Done Yet

- Patient search (stage 3).
- Add new patient form, duplicate warning and credentials screen (stages 4 to 6).
- Patient details page.

---

### 8. Design Choices

| Decision | Source | Justification |
|---|---|---|
| The page keeps using the data from `getPatientList` through the API Client | from SDD | SDD section 4 (PatientAPI) and section 3.2. |
| Status names Complete, On track and Behind | from RAD | RAD section 3.4.4, Figure 7 (patient list mockup). |
| A patient who has not played for 3 days is highlighted as low activity | from RAD | RAD UC-07, ALT 4b. |
| Separate `StatusBadge` component with both a symbol and text | my decision | Keeps colour from being the only signal and keeps `PatientListPage.jsx` short. |
| The exact badge colours, the symbols `✓`, `→` and `!` | my decision | Clear contrast and readability. |
| The low-activity line and its wording | my decision | The RAD says "highlight"; the short label is mine. |
| The tooltip and the screen-reader-only text | my decision | Explains the short label without crowding the table, and works on touch screens. |
| The amber row highlight with a left border | my decision | Lets a physiotherapist spot the row at a glance. |
| Showing the warning separately from the status | my decision | The backend keeps `status` and `low_activity` independent. |
| Strict `patient.low_activity === true` check | my decision | A missing or null field never triggers the warning. |
| Neutral grey badge for unknown status values | my decision | An unexpected value from the server is still shown, without a misleading colour. |
| The legend line under the table | my decision | Explains the week rule and the 3-day rule in one place. |

---

## Stage 3: Search

This stage enables the Search box on the "My Patients" page to filter the loaded patient list by name or username in the browser (RAD section 3.4.4, Figure 7).

---

### 1. Files Changed

- `web-dashboard/src/utils/patientFormat.js`: Added `matchesSearch(patient, query)` and `normalizeSearchText(text)`.
- `web-dashboard/src/pages/PatientListPage.jsx`: Added controlled `searchText` state, `useMemo` filtering, `"Showing X of Y patients"` counter, no-match row with `"Clear search"` button, and Escape-key clearing.
- `web-dashboard/src/pages/PatientListPage.css`: Added enabled/disabled input states, `.search-count`, `.no-match-cell`, and `.btn-clear-search` styles.

---

### 2. Matching Rule and Examples

`matchesSearch(patient, query)` normalizes both the query and the patient's `name` and `username` by trimming outer spaces, collapsing internal whitespace runs to one space, and calling `toLowerCase()`. Accents are not removed, and no other fields are searched. A patient matches when the normalized `name` OR normalized `username` contains the normalized query. An empty query matches all patients. Filtering runs in the browser (`useMemo`) without modifying the original `patients` array or changing the server's row order.

#### Examples (sample list: `layla30` Layla Test, `mohamad`, `qusai22` Qusai Ahmad, `qusai35` Qusai Ahmad, `qusai22_2` Qusai Ahmad):

| Query | Matching rows / result |
|---|---|
| `"qusai"` | Shows 3 rows (`qusai22`, `qusai35`, `qusai22_2`). |
| `"22"` | Shows 2 rows (`qusai22` and `qusai22_2`). |
| `"  QUSAI   ahmad "` | Shows 3 rows (`qusai22`, `qusai35`, `qusai22_2`). |
| `"mohamad"` | Shows 1 row (`mohamad`). |
| `"zzz"` | Shows `"No patients match your search."` and `"Clear search"`. |

---

### 3. Search States

- **Disabled when not ready**: The input (`maxLength={100}`, `autoComplete="off"`) is enabled only when `status === "ready"` and the list has at least one patient; during loading, error, or empty list (`"No patients yet."`), it stays disabled.
- **Matching results**: Shows only matching rows and displays `"Showing X of Y patients"` (`aria-live="polite"`) next to the search box.
- **No matches**: Shows one table row (`role="status"`) with `"No patients match your search."` and a `"Clear search"` button that clears the query and returns focus to the input. The table frame and legend stay visible.
- **Keyboard & Refresh**: Pressing `Escape` inside the input clears the query. Clicking **Refresh** or **Try again** keeps `searchText` and re-applies the filter to the newly loaded list.

---

### 4. How to Run and Test It

1. Build check inside `C:\Projects\emg-rehab-dashboard\web-dashboard`:
   ```powershell
   cd C:\Projects\emg-rehab-dashboard\web-dashboard
   npm run build
   ```
2. Start the backend and frontend dev servers (same commands as Stage 1) and test:
   - **(a)** Open "My Patients": the search box becomes active once the list loads.
   - **(b)** Type `"qusai"`: 3 rows appear and `"Showing 3 of 5 patients"` shows next to the box.
   - **(c)** Type `"22"`: `qusai22` and `qusai22_2` appear.
   - **(d)** Type `"  QUSAI   ahmad "`: the same 3 rows appear.
   - **(e)** Type `"zzz"`: `"No patients match your search."` and `"Clear search"` appear; clicking `"Clear search"` restores all 5 rows and puts focus back in the input.
   - **(f)** Press `Escape` inside the search input: the query clears.
   - **(g)** With `"mohamad"` in the search box, click **Refresh**: the list reloads and `"mohamad"` stays in the box.
   - **(h)** Stop the backend and click **Refresh**: the error state shows and the search box is disabled.
   - **(i)** Log in as a physiotherapist without patients: `"No patients yet."` shows and the search box is disabled.
   - **(j)** Verify low-activity rows, status badges, and the legend still render properly.
   - **(k)** Resize to 375px phone width: no horizontal scroll appears on the page.

---

### 5. Known Limits

- Search covers only the list already loaded in memory (there is no backend search).
- Accents are not removed, so `"elodie"` does not find `"Élodie"`.
- Lower-casing uses the browser's default rules (`toLowerCase()`), which can differ for some Turkish letters.
- A name such as "İlker" typed in lower case may not match, because the browser's `toLowerCase()` handles the Turkish dotted capital İ differently.
- Search text is not kept when the page is reloaded.

---

### 6. What is NOT Done Yet

- Add new patient form (stages 4 to 6).
- Duplicate patient warning.
- One-time credentials screen.
- Patient details page.

---

### 7. Design Choices

| Decision | Source | Justification |
|---|---|---|
| Search box on the patient list | from RAD | RAD section 3.4.4, Figure 7 patient list mockup. |
| Page keeps using data from `getPatientList` through the API Client and sends nothing new to the backend | from SDD | SDD sections 4 and 3.2. |
| Searching `name` and `username` | my decision | Covers both the patient's full name and generated login identifier. |
| Placeholder `"Search by name or username..."` | my decision | Tells the physiotherapist which fields can be searched. |
| Normalization rules (trim, collapse spaces, `toLowerCase`) | my decision | Handles accidental extra spaces and mixed casing cleanly. |
| Filtering in the browser (`useMemo`) | my decision | Instant feedback with zero extra backend requests while preserving server order. |
| `"Showing X of Y patients"` counter (`aria-live="polite"`) | my decision | Gives immediate visual and screen-reader feedback on match count. |
| `"No patients match your search."` row and `"Clear search"` button | my decision | Distinguishes zero search matches from an empty patient roster (`"No patients yet."`). |
| Clearing the query on `Escape` | my decision | Standard keyboard shortcut for search inputs. |
| Keeping the search text on **Refresh** | my decision | Avoids losing the user's active filter when refreshing data. |
| `maxLength={100}` on the search input | my decision | Reasonable upper bound for name/username queries. |
| Not removing accents | my decision | Keeps matching simple and consistent with browser `toLowerCase()`. |

---

## Stage 4: Add patient form

This stage adds the "Add new patient" form page at `/patients/new`, wires it to `POST /api/patients/` via `createPatient()`, and displays a temporary one-time credentials confirmation after creation (RAD UC-01, Figure 8).

---

### 1. Files Created or Changed

#### Created Files:
- `web-dashboard/src/pages/AddPatientPage.jsx`: Form page with client-side validation, submit guards, error handling, and temporary credentials confirmation.
- `web-dashboard/src/pages/AddPatientPage.css`: Styles for the form, field errors, alert banner, and confirmation card.

#### Changed Files:
- `web-dashboard/src/services/apiClient.js`: Added and exported `createPatient(data)`.
- `web-dashboard/src/App.jsx`: Added the protected nested route `path="patients/new"` rendering `AddPatientPage`.
- `web-dashboard/src/pages/PatientListPage.jsx`: Enabled `"Add new patient"` as a `<Link to="/patients/new">` and removed its placeholder tooltip.
- `web-dashboard/src/pages/PatientListPage.css`: Styled `.btn-add-patient` as an active primary black button.

---

### 2. Route and Form Fields

- **Route**: `/patients/new` (nested inside the protected `Layout` route in `App.jsx`).
- **Initial focus**: The `Name` field receives focus automatically when the page opens.
- **Buttons**: `"Create patient"` (primary black, submits the `<form>`) and `"Cancel"` (secondary, returns to `"/"` without sending any request).

| Label | Required | Limits | Browser Error Messages |
|---|---|---|---|
| `Name (required)` | Yes | Trimmed, 1–255 characters | `"Enter the patient's name."` / `"The name is too long (255 characters at most)."` |
| `Age (required)` | Yes | Digits only, whole number 1–120 | `"Enter the patient's age."` / `"Age must be a whole number from 1 to 120."` |
| `Target muscle (required)` | Yes | Trimmed, 1–100 characters | `"Enter the target muscle."` / `"The target muscle is too long (100 characters at most)."` |
| `Planned sessions per week (required)` | Yes | Digits only, whole number 1–14 | `"Enter the planned sessions per week."` / `"Sessions per week must be a whole number from 1 to 14."` |
| `Notes` | No | Optional, max 1000 characters | `"Notes are too long (1000 characters at most)."` |

A hint under `Target muscle` reads: `"For example: forearm, biceps, quadriceps."`

---

### 3. Validation Rules

On submit, all fields are validated in the browser before any API call is made. If any field is invalid, nothing is sent, each error appears under its field (`role="alert"`, `aria-invalid="true"`, `aria-describedby`), and focus moves to the first invalid field. Editing a field clears its error message. Valid values are sent with trimmed strings, `Number(age)`, `Number(sessions_per_week)`, and trimmed `notes` (`""` when empty), without `confirm_new`.

---

### 4. Submit States

| Situation | What the user sees |
|---|---|
| Request in flight | `"Create patient"` is disabled and shows `"Creating..."`; inputs are `readOnly`; a `useRef` guard ignores a second submit. |
| `201 Created` | The form is replaced by the temporary `"Patient created"` confirmation screen. |
| `400 Bad Request` | Server field errors appear under the matching fields (unknown fields appear in a top alert); focus moves to the first error field; typed values stay. |
| `409 Conflict` | Top alert (`role="alert"`): `"A patient with the same name and age already exists. (Choosing between opening the existing record and creating anyway comes in the next stage.)"`; typed values stay. |
| Network error | Top alert: `"Cannot reach the server."` with a `"Try again"` button that resends the same values; typed values stay. |
| Other error | Top alert: `"Something went wrong. Please try again."` |

---

### 5. Temporary Confirmation and In-Memory Credentials

After a `201`, `AddPatientPage` renders `"Patient created"` with two read-only, selectable inputs (`autoComplete="off"`) for `Username` and `Password`, the bold warning `"Save these now. The password is shown only once and cannot be recovered."`, `"Give them to the patient so they can log in to the game."`, and `"Back to patient list"`. Credentials are stored only in React component state—never in URLs, router state, history state, `localStorage`, `sessionStorage`, or logs—and are cleared on unmount.

---

### 6. How to Run and Test It

1. Build check inside `C:\Projects\emg-rehab-dashboard\web-dashboard`:
   ```powershell
   cd C:\Projects\emg-rehab-dashboard\web-dashboard
   npm run build
   ```
2. Start the backend and frontend dev servers (same commands as Stage 1) and test:
   - **(a)** Click **Add new patient** on the list: the form opens at `/patients/new` with the `Name` field focused.
   - **(b)** Press **Create patient** with empty fields: no request is sent, messages show under the four required fields, and focus goes to `Name`.
   - **(c)** Enter age `"abc"`, `"0"`, `"121"`, `"22.5"`, and sessions `"0"`, `"15"`: the matching age and sessions error messages show.
   - **(d)** Submit valid data (for example `"Sara Test"`, age `28`, `"forearm"`, `3`): the confirmation shows the username and a 12-character password with the one-time warning.
   - **(e)** Click **Back to patient list**: the new patient appears in the list.
   - **(f)** Reload the confirmation page before leaving: the credentials are gone and the empty form is shown.
   - **(g)** Register the same name and age again: the `409` message shows at the top and the typed values stay.
   - **(h)** Test logging in as the new patient using PowerShell against `POST /api/auth/login/` with `role: "patient"` and the shown credentials: returns `200 OK`.
   - **(i)** Stop the backend and click **Create patient**: `"Cannot reach the server."` with `"Try again"` shows and values stay; start the backend and click **Try again**: the patient is created once.
   - **(j)** Double-click **Create patient** quickly: only one patient is created.
   - **(k)** Click **Cancel**: returns to `/` without creating anything.
   - **(l)** Verify the sidebar, **Log out**, and 30-minute idle logout still work.
   - **(m)** Resize to 375px phone width: no horizontal scroll on the page.

---

### 7. Known Limits

- The `409` duplicate case shows only a plain message until stage 5.
- The credentials screen is temporary until stage 6.
- Form values are not saved if the user leaves `/patients/new`.
- Browser validation mirrors server rules, while the server remains the final authority.
- There is no autocomplete for `Target muscle`.

---

### 8. What is NOT Done Yet

- Duplicate warning choices (open existing record vs create anyway, stage 5).
- Real credentials screen with a **Copy** button (stage 6).
- Patient details page.

---

### 9. Design Choices

| Decision | Source | Justification |
|---|---|---|
| Form fields (`name`, `age`, `target muscle`, `planned sessions per week`, `notes`), `"Create patient"` and `"Cancel"` buttons, and title `"Add new patient"` | from RAD | RAD section 3.4.4, Figure 8. |
| Physiotherapist fills and submits the form; empty or invalid field shows an error and saves nothing | from RAD | RAD UC-01 steps 1–4 and ALT 3a. |
| Duplicate patient is warned about | from RAD | RAD UC-01 ALT 4a (choices implemented in stage 5). |
| Form calls `registerPatient` through the API Client | from SDD | SDD sections 4 and 3.2. |
| Credentials are shown once, at creation only | from SDD | SDD section 3.5, Table 1. |
| Error message with retry when the backend cannot be reached | from SDD | SDD section 3.7, Table 3. |
| Route `/patients/new` as a dedicated page | my decision | Matches clean URL navigation inside `Layout`. |
| Browser validation limits and error messages | my decision | Gives instant feedback matching backend rules. |
| Focusing the first wrong field on validation/server error | my decision | Improves keyboard and screen-reader usability. |
| `useRef` guard against double submits | my decision | Prevents duplicate POST requests from rapid double-clicks or repeated Enter presses. |
| `"Creating..."` loading button state and `readOnly` inputs | my decision | Signals in-flight submission while preserving visible values. |
| Temporary confirmation screen and wording | my decision | Shows one-time credentials cleanly until the final stage 6 screen. |
| Keeping credentials in component state only and clearing on unmount | my decision | Prevents accidental persistence or leakage in URLs, history, or web storage. |
| `notes` limit of 1000 characters | my decision | Reasonable upper bound for clinical notes in the form. |
| Hint text under `Target muscle` | my decision | Guides clinicians with common muscle examples. |
| Sending `age` and `sessions_per_week` as numbers (`Number(...)`) | my decision | Matches the backend serializer's strict integer expectation. |

---

## Stage 5: Duplicate warning

This stage replaces the temporary `409` message on `AddPatientPage` with an amber duplicate warning offering `"Open existing record"` and `"Create anyway"` (RAD UC-01 ALT 4a), and adds row highlighting on `PatientListPage`.

---

### 1. Files Changed

- `web-dashboard/src/pages/AddPatientPage.jsx`: Added the amber `duplicate-warning-box`, focus management, Name/Age edit clearing, and `confirm_new: true` handling for `"Create anyway"` and its `"Try again"` retry.
- `web-dashboard/src/pages/AddPatientPage.css`: Added amber styles for `.duplicate-warning-box` and its child elements.
- `web-dashboard/src/pages/PatientListPage.jsx`: Added `?highlight=<id>` query parameter reading, URL parameter removal (`replace: true`), search clearing when needed, smooth scroll-into-view, and the `"This is the existing record for <name>."` banner with `"Dismiss"`.
- `web-dashboard/src/pages/PatientListPage.css`: Added `.patient-row--highlight` (blue highlight winning over low-activity), `.patient-highlight-banner`, and `.btn-dismiss`.
- `web-dashboard/src/services/apiClient.js`: Unchanged (`createPatient(data)` already passes `confirm_new` through when supplied).

---

### 2. Warning Box and Button Actions

When `POST /api/patients/` returns `409 Conflict` with `existing_patient`, `AddPatientPage` shows an amber warning box (`role="alert"`) and moves focus to its title (`tabIndex={-1}`):
- **Title**: `"This patient already exists."`
- **Details**: `"Existing patient: <name>, age <age>, username <username>, target muscle <target_muscle>."`
- **Button 1 — `"Open existing record"`** (secondary): Navigates to `"/?highlight=<id>"` using `existing_patient.id` without sending any API request.
- **Button 2 — `"Create anyway"`** (primary, `type="button"`, not the default Enter target): Resends the same form values with `confirm_new: true`, disabled and showing `"Creating..."` while running, protected by the same `useRef` double-submit guard.
- **Help line**: `"Choose Create anyway only if this is a different person with the same name and age."`
- **When it disappears**: Editing `Name` or `Age` clears the warning and stored `existing_patient`. Editing `Target muscle`, `Planned sessions per week`, or `Notes` keeps the warning visible.

---

### 3. Highlight on the Patient List

- **How it is passed**: `AddPatientPage` navigates to `"/?highlight=<id>"`.
- **What the user sees**: Once `status === "ready"`, if `highlight` is a plain positive integer matching a patient in the loaded list, that row gets `.patient-row--highlight` (background `#e8f1fb`, `4px` left border `#1a4f8a`, overriding `.patient-row--low-activity`), scrolls into view (`block: "center"`, respecting `prefers-reduced-motion`), clears `searchText` if it would hide the row, and shows `"This is the existing record for <name>."` with a `"Dismiss"` button above the table (`role="status"`).
- **When it goes away**: The `"highlight"` query parameter is removed immediately with `replace: true` so reloading or pressing Back does not re-trigger it. The highlight and banner stay until the user clicks `"Dismiss"`, edits the search box, clicks `"Refresh"`, or leaves the page.

---

### 4. Table of Situations

| Situation | What happens |
|---|---|
| `409` returned on `"Create patient"` | Amber warning box appears; focus moves to `"This patient already exists."`; nothing is created. |
| Click `"Open existing record"` | Navigates to `"/?highlight=<id>"`; list loads, scrolls to and highlights the matching row in blue, and shows the status banner. |
| Click `"Create anyway"` and `201` returns | Shows the temporary `"Patient created"` confirmation with the new suffixed username (e.g. `_2`) and one-time password. |
| Click `"Create anyway"` and network fails | Shows `"Cannot reach the server."` with `"Try again"`; clicking `"Try again"` resends with `confirm_new: true`. |
| User edits `Name` or `Age` | Warning box disappears and `existing_patient` is cleared. |
| `highlight` ID is invalid or not in the list | Query parameter is removed with `replace: true` and the list renders normally with no error or highlight. |

---

### 5. How to Run and Test It

1. Build check inside `C:\Projects\emg-rehab-dashboard\web-dashboard`:
   ```powershell
   cd C:\Projects\emg-rehab-dashboard\web-dashboard
   npm run build
   ```
2. Start the backend and frontend dev servers (same commands as Stage 1) and test with an existing patient (for example `qusai22`, `Qusai Ahmad`, age `22`):
   - **(a)** Open **Add new patient**, enter `"Qusai Ahmad"`, `22`, `"forearm"`, `3`, and press **Create patient**: the amber warning appears with the existing patient's details and two buttons; focus is on the title; nothing was created.
   - **(b)** Press **Open existing record**: the list opens, the `qusai22` row is highlighted in blue and scrolled into view, and `"This is the existing record for Qusai Ahmad."` shows; press `F5`: no highlight remains.
   - **(c)** Go back, repeat **(a)**, then edit the age to `23`: the warning disappears.
   - **(d)** Repeat **(a)** and press **Create anyway**: the temporary confirmation shows a username with `_2` or `_3` and a password; the list then has one more `Qusai Ahmad`.
   - **(e)** Double-click **Create anyway**: only one patient is created.
   - **(f)** Repeat **(a)**, stop the backend, press **Create anyway**: `"Cannot reach the server."` with `"Try again"` shows; start the backend and press `"Try again"`: exactly one patient is created and it is the `"Create anyway"` one.
   - **(g)** Search `"qusai"` in the list, then arrive via **Open existing record**: the search is cleared if needed and the row is highlighted.
   - **(h)** Type `/?highlight=abc` and `/?highlight=999999` in the address bar: the list shows normally without errors.
   - **(i)** **Create patient** still works for a new name and validation messages still work.
   - **(j)** Sidebar, **Log out**, and idle logout still work.
   - **(k)** Resize to 375px phone width: no horizontal scroll on the page.

---

### 6. Known Limits

- `"Open existing record"` goes back to the patient list because there is no patient details page yet.
- The highlight is shown only if the patient is in the loaded list.
- The duplicate rule is the backend's (same name and age, compared without capitals and extra spaces) and the dashboard cannot change it.
- The `409` response body shows the oldest matching patient only.

---

### 7. What is NOT Done Yet

- Real credentials screen with a **Copy** button (stage 6).
- Patient details page.

---

### 8. Design Choices

| Decision | Source | Justification |
|---|---|---|
| When the patient already exists, warn the physiotherapist and offer to open the existing record instead of creating a duplicate | from RAD | RAD UC-01, ALT 4a; RAD section 3.4.3, Figure 3 sequence diagram (`"Display warning with Open existing record"`). |
| `registerPatient` returns a warning instead of creating the patient when it already exists, and the page uses it through the API Client | from SDD | SDD sections 4 and 3.2. |
| The dashboard never learns about other physiotherapists' patients because the backend only compares the physiotherapist's own patients | from SDD | SDD section 3.5. |
| `"Create anyway"` button and `confirm_new: true` | my decision | RAD only offers opening the existing record; `"Create anyway"` handles different patients who share name and age. |
| Help line under the warning buttons | my decision | Explains when `"Create anyway"` should be used. |
| Amber warning box styling | my decision | Distinguishes a recoverable duplicate warning from red validation or server errors. |
| Moving focus to the warning title (`tabIndex={-1}`) | my decision | Ensures keyboard and screen-reader users notice the warning immediately. |
| Hiding the warning when `Name` or `Age` changes | my decision | Those two fields define the duplicate check, so changing either invalidates the warning. |
| Opening the existing record as a highlighted row in the list | my decision | Bridges the missing patient details page until a dedicated details route is built. |
| Passing the patient ID via `?highlight=<id>` query parameter | my decision | Clean URL mechanism that avoids storing transient UI state in web storage. |
| Blue highlight style (`.patient-row--highlight`) overriding low-activity | my decision | Makes the located record visually distinct from the amber low-activity row. |
| `"This is the existing record for <name>."` banner with `"Dismiss"` | my decision | Explains why the row is highlighted and lets the user clear it explicitly. |
| Removing `?highlight` with `replace: true` after reading it | my decision | Prevents browser reload or Back navigation from re-triggering the highlight. |
| Smooth `scrollIntoView({ block: "center" })` respecting `prefers-reduced-motion` | my decision | Brings the existing row into view comfortably without jarring motion for sensitive users. |

---

## Stage 6: Credentials screen

This stage replaces the temporary confirmation on `AddPatientPage` with the real one-time `CredentialsCard` screen (`RAD 3.4.4, Figure 9`) and adds leave-confirmation protection when the password has not been copied yet.

---

### 1. Files Created or Changed

#### Created Files:
- `web-dashboard/src/components/CredentialsCard.jsx`: Displays the one-time username and password, Show/Hide toggle, Copy button, and warning text.
- `web-dashboard/src/components/CredentialsCard.css`: Responsive grid layout (side-by-side on wide screens, stacked at `<= 600px`) and button/status styles.

#### Changed Files:
- `web-dashboard/src/pages/AddPatientPage.jsx`: Replaced the temporary confirmation block with `<CredentialsCard />`, added `hasCopied` state, inline `"Stay"` / `"Leave"` confirmation (`role="alertdialog"`), and `beforeunload` protection.
- `web-dashboard/src/pages/AddPatientPage.css`: Replaced temporary confirmation styles with `.leave-confirm-box` amber dialog styles.

---

### 2. The Credentials Screen

- **Title & Intro**: `"Patient created"` (receives focus via `tabIndex={-1}` on appearance) and `"Share these login details with the patient (<name>)."`
- **Fields**: Two read-only, monospace inputs (`autoComplete="off"`):
  - `Username`: `type="text"`, selectable.
  - `Password`: `type="password"` (hidden by default) with `spellCheck={false}`, reset to hidden every time the card appears. A **Show** / **Hide** button (`aria-pressed`, `aria-label`) toggles visibility.
- **Buttons**: **Copy** (primary) and **Back to patient list** (secondary, calls `onBackToList`).
- **Warning**: Bold `"Save these now. The password is shown only once and cannot be recovered."` and `"Give them to the patient so they can log in to the game."`

---

### 3. Copy Behavior

Clicking **Copy** writes exactly two lines via `navigator.clipboard.writeText`:

```text
Username: <username>
Password: <password>
```

- Works whether the password is hidden or shown.
- **Success**: Shows `"Copied. Paste it somewhere safe."` (`role="status"`) for 3 seconds and sets `hasCopied = true` via `onCopied()`.
- **Failure** (Clipboard API missing or rejected): Shows `"Could not copy. Select the text and copy it yourself."` (`role="alert"`), reveals the password so the user can select it manually, and leaves `hasCopied = false`. Copied text is never logged.

---

### 4. Leave Warning and In-Memory Credentials

- **In-memory only**: Credentials live strictly in `AddPatientPage` React state and are cleared on unmount or when leaving. They are never placed in URLs, router state, history state, `localStorage`, `sessionStorage`, or logs.
- **Back to patient list**: When `hasCopied` is `false`, clicking **Back to patient list** opens an amber confirmation (`role="alertdialog"`): `"You haven't copied the password. It cannot be shown again. Leave anyway?"` with **Stay** (default focus, closes dialog) and **Leave** (clears credentials and navigates to `/`). When `hasCopied` is `true`, **Back to patient list** navigates to `/` immediately.
- **Tab close / reload**: A `window` `beforeunload` listener runs only while credentials are shown and `hasCopied` is `false`.
- **Router blocker note**: `useBlocker` from `react-router-dom` requires a data router (`createBrowserRouter`), whereas `main.jsx` uses `<BrowserRouter>` and cannot be edited in this stage. Calling `useBlocker` under `<BrowserRouter>` throws a runtime error, so the router blocker for sidebar links and browser Back was skipped.
- Sidebar links and the browser Back button are therefore NOT protected: leaving through them without copying loses the password.
- **Normal form**: Navigation is never blocked while the form, validation errors, or duplicate warning are shown.

---

### 5. Table of Situations

| Situation | What happens |
|---|---|
| `201 Created` on `"Create patient"` | `CredentialsCard` appears with title focused and password hidden. |
| `201 Created` on `"Create anyway"` | Same `CredentialsCard` appears with the new suffixed username and password. |
| Click **Copy** (clipboard works) | `"Copied. Paste it somewhere safe."` shows for 3 seconds; `hasCopied` becomes `true`. |
| Click **Copy** (clipboard blocked) | `"Could not copy. Select the text and copy it yourself."` shows; password becomes visible; `hasCopied` stays `false`. |
| Click **Back to patient list** after copying | Navigates to `/` immediately and clears credentials. |
| Click **Back to patient list** without copying, then **Stay** | Amber dialog opens with **Stay** focused; clicking **Stay** closes it and keeps credentials. |
| Click **Leave** in the dialog | Clears credentials and navigates to `/`. |
| Close or reload tab without copying | Browser shows its native leave-site confirmation prompt. |

---

### 6. How to Run and Test It

1. Build check inside `C:\Projects\emg-rehab-dashboard\web-dashboard`:
   ```powershell
   cd C:\Projects\emg-rehab-dashboard\web-dashboard
   npm run build
   ```
2. Start the backend and frontend dev servers (same commands as Stage 1) and test:
   - **(a)** Register a new fake patient: the screen shows `"Patient created"`, `"Share these login details with the patient"`, username, password as dots, and **Show**, **Copy**, and **Back to patient list** buttons.
   - **(b)** Click **Show** and **Hide**: password reveals and hides again.
   - **(c)** Click **Copy** (also while hidden): `"Copied. Paste it somewhere safe."` shows; pasting into a text editor gives `Username: <u>` and `Password: <p>` on two lines.
   - **(d)** After **Copy**, click **Back to patient list**: navigates to `/` immediately.
   - **(e)** Register another patient and click **Back to patient list** without copying: the amber question appears; **Stay** closes it; click **Back to patient list** again and choose **Leave**: list opens and credentials are gone (browser Back shows an empty form).
   - **(f) & (g)** Clicking sidebar **Patients** or browser **Back** without copying: navigates without a router blocker because `main.jsx` uses `<BrowserRouter>` (`useBlocker` skipped).
   - **(h)** Close or reload the tab without copying: browser asks for confirmation.
   - **(i)** While the normal form is shown (no credentials), navigation is not blocked.
   - **(j)** `"Create anyway"` also ends on the new `CredentialsCard` screen.
   - **(k)** Log in as the new patient using PowerShell with `role: "patient"` and the copied password: returns `200 OK`.
   - **(l)** Resize to 375px phone width: fields stack vertically with no horizontal scroll on the page.
   - **(m)** Screen reader / keyboard: focus lands on the `"Patient created"` title first.

---

### 7. Known Limits

- The browser's tab-close (`beforeunload`) prompt cannot show custom text.
- The clipboard can be blocked by the browser or on a non-secure address (plain HTTP on another host), so **Copy** may fail and require manual selection.
- A password copied to the clipboard remains there until the user copies something else.
- Credentials are lost if the page is reloaded after the warning is accepted, by design.
- Screen sharing can expose the password while **Show** is active.
- `useBlocker` is not active because `main.jsx` uses `<BrowserRouter>` instead of `createBrowserRouter`.

---

### 8. What is NOT Done Yet

- Patient details page.
- Editing a patient.

---

### 9. Design Choices

| Decision | Source | Justification |
|---|---|---|
| Screen `"Patient created"` with `"Share these login details with the patient."`, `Username` and `Password` fields, **Copy** button, and **Back to patient list** button | from RAD | RAD section 3.4.4, Figure 9. |
| System creates a username and password for the patient and shows them to the physiotherapist | from RAD | RAD UC-01, step 5. |
| Credentials are shown once, at creation only, and cannot be viewed again (`"Passwords cannot be retrieved"`) | from SDD | SDD section 3.5, Table 1. |
| Hiding the password by default with **Show** / **Hide** toggle | my decision | Prevents shoulder-surfing when creating a patient in a shared clinic. |
| Exact two-line **Copy** format (`Username: ...` / `Password: ...`) | my decision | Easy for physiotherapists to paste into a message or printout for the patient. |
| Copy success (`3s` status) and failure (`alert`) messages | my decision | Clear feedback for both clipboard success and permission/HTTP failures. |
| Leave warning and **Stay** / **Leave** choice | my decision | Prevents accidental loss of one-time credentials before copying. |
| Skipping `useBlocker` under `<BrowserRouter>` | my decision | Calling `useBlocker` without a data router crashes in `react-router-dom` v7, and `main.jsx` is out of scope. |
| `beforeunload` prompt while credentials are uncopied | my decision | Protects against accidental tab close or page refresh. |
| Moving focus to the `"Patient created"` title (`tabIndex={-1}`) | my decision | Announces the new screen immediately to keyboard and screen-reader users. |
| Keeping `hasCopied` flag in component state | my decision | Avoids unnecessary leave prompts once the user has copied the credentials. |
| Revealing the password automatically when **Copy** fails | my decision | Lets the user select and copy the password manually without an extra click. |
| Showing the patient's name in the intro line (`Share these login details with the patient (<name>).`) | my decision | Helps the physiotherapist be sure which patient the credentials belong to. |

---

## Stage 7: Wrap-up

This stage adds no new code. It closes the card with a checklist before the commit.

---

### 1. What Is Complete and What Is Not Part of This Card

#### Complete:
- The patient list, status badges and low-activity warning, search, add patient form, duplicate warning and the one-time credentials screen (Stages 1 to 6).

#### Not part of this card:
- The patient details page (the overview with charts and session history) belongs to a later card and needs SessionAPI.
- Editing a patient is not built.
- Session history belongs to SessionAPI and the patient overview page.

---

### 2. Before You Commit

- [ ] `npm run build` in `web-dashboard` passes.
- [ ] `git status` does not list `.env`, `node_modules`, `dist`, or any file inside `backend-service/logs/` except `logs/.gitignore`.
- [ ] The report headings `Summary` and `Stage 1` to `Stage 7` each appear once (check with `Select-String -Path docs\REPORT_frontend_patients.md -Pattern "^## "`).
- [ ] No `localStorage`, `sessionStorage` or `console.log` in `src/pages` and `src/components`.

---

### 3. Design Choices

| Decision | Source | Justification |
|---|---|---|
| Summary and wrap-up sections added to the report | my decision | A reader can understand the card without reading every stage. |