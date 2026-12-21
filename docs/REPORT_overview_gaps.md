# Report: Overview gaps

## Summary

This report covers the work that closes gaps between the Patient Overview page and the
requirements in the RAD and the SDD. The work is done in stages.

- Stage 1 (done): the Patient Overview page now shows weekly adherence in the profile card,
  for example "Weekly adherence: 2 of 3 planned sessions completed this week".
- Stage 2 (done): the Patient Overview page now shows the patient's notes in the profile card,
  under the weekly adherence line, with the label "Notes". Empty notes are hidden.
- Stage 3 (done): the empty patient list ("No patients yet.") now has an "Add new patient" link
  to the registration form.
- The backend was not changed. The page uses data that the API already returns.

## Stage 1: Weekly adherence on the overview

### What was built

- A new line in the profile card on the Patient Overview page, under Age and Target muscle:
  "Weekly adherence: X of Y planned sessions completed this week".
  - X is `sessions_this_week` from `GET /api/patients/<id>/`.
  - Y is `sessions_per_week` from the same response.
  - The word is "session" when Y is 1, and "sessions" in all other cases.
- If either value is missing or is not a number, the line is hidden. The page never shows
  "undefined" or "NaN".
- The line is plain text. Its visible label "Weekly adherence:" is part of the sentence, so a
  screen reader reads the label and the numbers together.
- The text wraps at narrow widths. It uses the same font size and colours as the other details
  in the card.
- No new dependencies.

Before using the data, I checked the backend code:

- `backend-service/patients/services.py`: `_serialize_assignment` builds the patient object for
  both the patient list and the patient detail endpoint. So the overview line and the "This week"
  column on the patient list always show the same numbers.
- `sessions_this_week` comes from `done_this_week`. It counts only sessions with status
  `completed` between Monday 00:00 and the next Monday 00:00 (local week).
- `sessions_per_week` is the planned number of sessions per week (1 to 14, checked by the
  serializer).

### Files changed

- `web-dashboard/src/pages/PatientOverviewPage.jsx`: new helper `getWeeklyAdherenceText`
  and the new adherence line in the profile card.
- `web-dashboard/src/pages/PatientOverviewPage.css`: new classes `.overview-adherence` and
  `.overview-adherence-label`.
- `docs/REPORT_overview_gaps.md`: this report.

These parts were not changed: the low-activity banner, the charts, the session table, the date
filter and the backend.

### Why (labels)

- From RAD: RAD 3.2.2, UC-07 scenario. The overview shows "adherence (for instance, '2 of 3
  planned sessions this week')".
- From SDD: SDD 3.1 (Web Dashboard). The overview shows "session history, weekly adherence, and
  progress charts".
- My decision: the word "completed" is in the sentence, because the backend counts only completed
  sessions toward the weekly goal (patients app, REPORT_patientapi.md).

### How it was tested

- `npm run build` in `web-dashboard`: passed (Vite build finished with no errors).
- `npm run lint`: not run, because `package.json` has no `lint` script.
- Logic check: I ran the helper with Node on these inputs:
  - 2 and 3 gives "2 of 3 planned sessions completed this week".
  - 0 and 1 gives "0 of 1 planned session completed this week".
  - 0 and 3 gives "0 of 3 planned sessions completed this week".
  - A missing value, a text value ("2"), NaN, or no patient gives no line.
- Manual check (to be done in the browser):
  1. Log in and open the patient list. Note the "This week" column for ammar (id 17) and for
     patient 18.
  2. Open `/patients/17` (ammar, planned 3). The line should read "Weekly adherence: X of 3
     planned sessions completed this week", and X should match the "This week" column on the list.
  3. Open `/patients/18` (no sessions). The line should read "0 of Y planned sessions completed
     this week" (or "session" if Y is 1), and it should match the list.
  4. Make the window narrow (for example 360 px wide). The line should wrap and stay readable.
  5. Check that the low-activity banner, the charts, the table and the date filter look and work
     as before.

### What is not done yet

- No automated frontend test for the adherence line. The project has no frontend test setup yet.
- The line does not show weekly status (for example "on track" or "behind"), even though the API
  returns a `status` field.
- The line is about the current week only. It does not change when the date filter is used.
- Other overview gaps (if any) are planned for later stages.

## Stage 2: Patient notes on the overview

### What was built

- A "Notes" block in the profile card on the Patient Overview page, under the weekly adherence
  line. It shows the `notes` text from `GET /api/patients/<id>/`.
- The block is shown only when `notes` is text and is not empty after trimming. If notes are
  empty, only spaces, or missing, the block is hidden.
- The text is trimmed at the start and end. Line breaks inside the text are kept
  (`white-space: pre-wrap`). Long words wrap (`overflow-wrap: anywhere`), so the card does not
  overflow on narrow screens.
- The notes are rendered as plain text by React. No `dangerouslySetInnerHTML` is used, so any
  HTML in the notes is shown as text and is not run.
- The label "Notes" is a small heading above the text, styled like the "Age" and
  "Target muscle" labels. Screen readers can find it as a heading.
- No new dependencies.

Backend check (no backend change was needed):

- `backend-service/patients/services.py`: `get_patient_details` calls `_serialize_assignment`
  with `include_notes=True`. `list_patients` calls it with `include_notes=False`. So only the
  detail endpoint returns notes. The list endpoint never does.
- `get_patient_details` looks up the patient only among the logged-in physiotherapist's own
  assignments. A foreign or missing patient returns `None`, and `PatientDetailView`
  (`patients/views.py`) answers with the same 404 in both cases.
- Existing tests in `backend-service/patients/tests.py` already cover this:
  - `test_own_patient_returns_200_with_exact_12_fields` (own patient returns notes),
  - `test_list_excludes_sensitive_and_detail_only_fields` (the list has no notes),
  - `test_foreign_and_missing_patient_return_identical_404` (same 404 for foreign and missing).

### Files changed

- `web-dashboard/src/pages/PatientOverviewPage.jsx`: computes `patientNotes` (trimmed text or
  nothing) and shows the "Notes" block under the adherence line.
- `web-dashboard/src/pages/PatientOverviewPage.css`: new classes `.overview-notes`,
  `.overview-notes-label` and `.overview-notes-text`.
- `docs/REPORT_overview_gaps.md`: this section and one Summary bullet.

These parts were not changed: the backend, the adherence line, the low-activity banner, the
charts, the session table and the date filter.

### Why (labels)

- From SDD: SDD 3.5, Table 1 (access matrix). "View patient profile (name, age, target muscle,
  notes)" is allowed for the physiotherapist, own patients only.
- From RAD: RAD 3.2.1, UC-01. The registration form has a notes field, so the notes entered there
  should be visible on the patient's profile.
- My decision: the Notes block is hidden when the notes are empty (or only spaces).

### How it was tested

- `npm run build` in `web-dashboard`: passed (Vite build finished with no errors).
- `python manage.py test`: not run, because the backend was not changed. The existing backend
  tests listed above already cover notes on the detail endpoint, no notes on the list, and the
  same 404 for foreign and missing patients.
- Code check: searched `web-dashboard/src` for `dangerouslySetInnerHTML`. There are no matches.

### Manual check steps

1. Log in as a physiotherapist and open a patient who has notes (for example one registered with
   notes on the Add Patient page). The "Notes" block should appear under the weekly adherence
   line and show the same text.
2. Register a test patient with notes on two or more lines. On the overview, the line breaks
   should be kept.
3. Register a test patient with a very long word (for example 80 letters with no spaces) in the
   notes. Narrow the window to about 360 px. The text should wrap and stay inside the card.
4. Register a test patient with notes like `<b>hello</b>`. The overview should show the text
   `<b>hello</b>` exactly, not bold text.
5. Open a patient with empty notes (for example `/patients/18` if its notes are empty). There
   should be no "Notes" block and no empty space for it.
6. Open the patient list. It should still work, and the list response should not contain notes
   (browser DevTools, Network tab, `/api/patients/`).
7. Check that the adherence line, the low-activity banner, the charts, the table and the date
   filter look and work as before.

### What is not done yet

- No automated frontend test for the Notes block. The project has no frontend test setup yet.
- Notes cannot be edited from the overview page. They can be set only at registration.
- Very long notes are shown in full. There is no "show more" option.

## Stage 3: Add-patient link in the empty list

### What was built

- When the physiotherapist has no patients, the patient list shows "No patients yet." and,
  under it in the same table row, an "Add new patient" link to `/patients/new`.
- The link is a react-router `Link`, so it is a normal `<a>` element. It can be reached with Tab
  and opened with Enter. It has a visible focus outline.
- The link is styled like the "Clear search" button on the same page (white background, grey
  border, bold small text).
- This closes the open point in `docs/REPORT_frontend_patients.md`, which said the link "comes in
  a later stage".
- No new dependencies. No backend change.

These parts were not changed: the top "Add new patient" button, the search box (it is still
disabled when the list is empty), the "No patients match your search." state, the loading and
error states, and the table rows.

### Files changed

- `web-dashboard/src/pages/PatientListPage.jsx`: the empty-state cell now holds the text in a
  `<p>` and the new `Link`.
- `web-dashboard/src/pages/PatientListPage.css`: new classes `.no-patients-text` and
  `.btn-empty-add-patient` (with hover and focus styles).
- `docs/REPORT_overview_gaps.md`: this section and one Summary bullet.

### Why (labels)

- From RAD: RAD 3.2.1, UC-07, ALT 2a. "There are no assigned patients. The system shows an empty
  list with a link to add a patient (UC-01)."
- From RAD: RAD 3.2.2, UC-07 scenario says the same.

### How it was tested

- `npm run build` in `web-dashboard`: passed (Vite build finished with no errors).
- No automated frontend test, because the project has no frontend test setup yet.

### Manual check steps

You need a physiotherapist account with no patients. The name `dr_test_physio` appears only in
the backend test code (it is created in a temporary test database), so it is not a real account.
To create an empty account through the Django admin:

1. In `backend-service`, with the venv on, start the server: `python manage.py runserver`.
2. If you have no admin user yet, create one with `python manage.py createsuperuser`. Type the
   password at the prompt. Do not write it in any file or report.
3. Open `http://localhost:8000/admin/` and log in with the admin user.
4. Go to Data Access, Physiotherapists, and click "Add".
5. Fill in a username (for example `dr_empty`), a full name, and a password. Type the password in
   the form only. The admin hashes it when you save (`data_access/admin.py`). Click "Save".
6. Do not add any Assignment for this physiotherapist, so the account has no patients.

Then check the dashboard:

1. Log in to the dashboard as the empty physiotherapist.
2. The patient list shows "No patients yet." and, under it, the "Add new patient" link.
3. The search box is disabled.
4. Press Tab until the link has focus. A focus outline is visible. Press Enter. You land on the
   Add new patient form (`/patients/new`).
5. Go back and click the link with the mouse. You land on the same form.
6. Log in as a physiotherapist who has patients. The empty-state link does not appear, and the
   top "Add new patient" button, the search, and "No patients match your search." work as before.

### What is not done yet

- No automated frontend test for the empty state.
- After you add the first patient and go back to the list, the patient appears as usual. Nothing
  new was built for that flow.


cd C:\Projects\emg-rehab-dashboard
@'

## Stage 4: Final check

### Results

| Check | Result |
|---|---|
| Backend tests (`python manage.py test`) | 167 tests, OK (the backend was not changed in this task) |
| Frontend build (`npm run build`) | Passed |
| Stage 1: weekly adherence | Passed. Patient ammar shows "0 of 3 planned sessions completed this week", the same as the "This week" column (0 / 3) in the list |
| Stage 2: notes | Passed. A test patient with two lines of notes shows both lines. The text `<b>hello</b>` is shown as plain text. A patient without notes has no Notes block |
| Stage 3: empty list link | Passed. A physiotherapist with no patients sees "No patients yet." with an "Add new patient" link. The search box is disabled. Tab reaches the link and Enter opens the form |

### Checks not done

- Narrow window (about 360 px) for the new parts: not tested. It is not a requirement in the RAD or the SDD.
- Edge: the new parts were checked in Chrome only.
- A very long word in the notes: not tested.

### What is not done yet

- No automated frontend tests exist in the project.
- Notes can be set only when the patient is registered. They cannot be edited.
- The adherence line shows only the current week.

### Conclusion

The three gaps found in the RAD and SDD check are closed: weekly adherence (RAD UC-07 scenario, SDD 3.1), patient notes (SDD 3.5 Table 1) and the add-patient link in the empty list (RAD UC-07 ALT 2a). The backend was not changed.
'@ | Add-Content -Path docs/REPORT_overview_gaps.md -Encoding utf8
Select-String -Path docs/REPORT_overview_gaps.md -Pattern "^## "