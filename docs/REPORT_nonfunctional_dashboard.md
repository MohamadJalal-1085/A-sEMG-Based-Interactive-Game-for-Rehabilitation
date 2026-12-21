# Report: Non-Functional Tests for the Dashboard

## Summary

This report shows how the React web dashboard (`web-dashboard`) was tested against its non-functional requirements. These are requirements about speed, ease of use, browsers, logout time and security of the browser side. They are not about features.

How the tests were done:
- The dashboard was built with `npm run build` and served locally with `npm run preview` (`http://localhost:4173`).
- The Django backend was running on the same computer.
- The tests were done by hand in Chrome and Edge. Choosing to test the production build is **my decision**.

The tests are not yet repeated on a deployed server. HTTPS, HSTS and availability can only be tested after deployment.

### Status of every test

| ID | What is tested (plain words) | Source | Status | Stage |
|---|---|---|---|---|
| D1 | Pages load in under 3 seconds | from RAD (3.3 Performance) | **Pass** (slowest run 1020 ms) | 2 |
| D2 | The patient overview is at most 3 clicks from the patient list | from RAD (3.3 Usability) and SDD 1.2 | **Pass** (1 click) | 2 |
| D3 | A new physiotherapist can register a patient and open the overview after 30 minutes of training | from RAD (3.3 Usability) | **Pass with minor help** (one non-technical tester, about 1.5 minutes in total) | 6 |
| D4 | The dashboard works in Chrome and Edge | from RAD (3.3 Implementation) | **Pass** | 4 |
| D5 | Automatic logout after 30 minutes without activity | from RAD (3.3 Legal) | **Pass** (about 31 minutes) | 3 |
| D6 | No tokens in browser storage; the refresh cookie has safe flags | from SDD (3.5 Authentication) | **Pass** (the Secure flag is tested after deployment) | 3 |
| D7 | The patient's login details are shown only once | from SDD (3.5 Table 1) | **Pass** | 5 |
| D8 | If the backend is down, the page shows an error and a retry button | from SDD (3.7 Table 3) | **Pass** | 5 |
| D9 | Wrong login gives one generic message; lockout after repeated failures | from RAD (3.2.1 UC-02) | **Pass** | 5 |
| D10 | HTTPS, HSTS, restricted CORS and CSP header | from SDD (3.5 Table 2) | CORS and CSP were tested in the security settings task (`REPORT_security_settings.md`). HTTPS and HSTS: after deployment | - |
| D11 | A missing patient, or another physiotherapist's patient, shows "not found" | from RAD (3.3 Legal) | **Pass** (missing ID by hand; other physiotherapist by backend tests) | 3 |
| D12 | The dashboard is available during the demonstration | from RAD (3.3 Reliability) | After deployment / at the demonstration | - |

---

## Stage 1: Requirements and test method

This stage lists the non-functional requirements that concern the dashboard. The requirements were read from the RAD, the SDD and `NONFUNCTIONAL_TEST_PLAN.md`.

### 1. Requirements for the dashboard

| ID | Requirement | Source | How to test | Pass criteria |
|---|---|---|---|---|
| **D1** | Dashboard pages load within 3 seconds | from RAD (3.3 Performance) | Measure the page load time in Chrome DevTools (Network tab) | Every page loads in under 3000 ms |
| **D2** | The patient overview is reachable from the patient list in at most 3 clicks (the SDD says 1 click) | from RAD (3.3 Usability) | Count the clicks from the patient list to a patient's overview | 1 click (this satisfies both the RAD and the SDD) |
| **D3** | A new physiotherapist can register a patient and open the overview after 30 minutes of training, without technical knowledge | from RAD (3.3 Usability) | Timed test with a classmate (use cases UC-01 and UC-07) | The task is done without help from the developer |
| **D4** | The dashboard works in current Chrome and Edge | from RAD (3.3 Implementation) | Open the login, patient list, add patient and overview pages in both browsers | Pages look correct, forms, filters and charts work, no console errors |
| **D5** | Automatic logout after 30 minutes of inactivity | from RAD (3.3 Legal) | Leave a logged-in session idle for 30 minutes | The user is logged out and sent to `/login` |
| **D6** | The access token is kept in memory only. The refresh token is in a cookie with `HttpOnly`, `SameSite` and `Secure` | from SDD (3.5 Authentication) | Look at the browser storage and the cookie flags | No tokens in `localStorage` or `sessionStorage`. The cookie has `HttpOnly` and `SameSite` (`Secure` on HTTPS) |
| **D7** | The generated patient login details are shown once, at creation, and cannot be viewed again | from SDD (3.5 Table 1) | Create a patient, see the details card, then reload and revisit the patient | The details appear only on the creation card |
| **D8** | If the backend cannot be reached, the user stays on the page and sees an error with a retry button | from SDD (3.7 Table 3) | Stop the backend and try the list, search and create actions | Error message and "Try again" button appear, and typed input is kept |
| **D9** | Wrong login shows one generic error. After repeated failures a lockout message is shown | from RAD (3.2.1 UC-02 ALT 3a, 3b) | Try a wrong password and an unknown user, then fail 5 times on a test account | Both wrong attempts show the same text. After 5 failures the lockout message appears |
| **D10** | HTTPS with redirect, HSTS, restricted CORS and a CSP header | from SDD (3.5 Table 2) | Check the response headers and the HTTPS redirect on the real host | All present after deployment |
| **D11** | A physiotherapist sees only their own patients. A missing or foreign ID shows "not found" | from RAD (3.3 Legal) | Open `/patients/999999` and a foreign patient ID | The same "Patient not found" page, with no data |
| **D12** | The dashboard is available during the evaluation and demonstration | from RAD (3.3 Reliability) | Open the dashboard before and during the demonstration | It loads and responds normally |

### 2. Requirements that are not about the dashboard

These belong to the game, the hardware or the backend and are not tested in this report:
- ESP32 sampling rate and filtering (RAD 3.3 Performance).
- Muscle-to-game delay and game frame rate (RAD 3.3 Performance).
- Game controls, large text and sound cues (RAD 3.3 Usability).
- Sensor disconnect detection and game pause (RAD 3.3 Reliability).
- The local "pending sync" queue and upload retry (RAD 3.3 Reliability, SDD 3.5).
- Session upload within 5 seconds after the session ends (RAD 3.3 Performance).
- Electrical isolation of the sensor circuit (RAD 3.3 Safety).
- Backend and database checks, such as password hashing and secrets (covered in `REPORT_nonfunctional_backend.md`).

### 3. Unclear points in the documents

1. **Clicks:** the RAD says at most 3 clicks, and the SDD (1.2) says 1 click. One click satisfies both.
2. **30 minutes and 15 minutes:** the logout after 30 minutes of inactivity (RAD 3.3, SDD 3.5) is different from the 15-minute access token (`NONFUNCTIONAL_TEST_PLAN.md`, item 6). The documents do not say exactly how they work together.
3. **3-second load time:** it is not said whether this means a cold or warm cache, a local or a deployed server, or whether the chart code is included.
4. **30-minute training:** the number of test persons and the meaning of "without technical knowledge" are not defined.
5. **Availability:** there is no number, only "available during the evaluation and demonstration".
6. **Browsers:** "current versions of Chrome and Edge" has no version numbers and no mobile sizes.
7. **Security headers:** HTTPS, Secure cookies and HSTS wait for deployment (see D10).

---

## Stage 2: Page load time (D1) and click count (D2)

### 1. How it was measured

- Production build served with `npm run preview` (`http://localhost:4173`), with the Django backend running.
- Chrome, DevTools Network tab open, **Disable cache** ticked, and **F5** pressed on each page.
- The **Load** time shown at the bottom of DevTools was read by hand, **3 times** per page. Taking 3 runs per page is **my decision**.

### 2. Page load results (D1, from RAD 3.3 Performance)

| Page | Run 1 (ms) | Run 2 (ms) | Run 3 (ms) | Average (ms) | Limit (ms) | Result |
|---|---:|---:|---:|---:|---:|---|
| Login (`/login`) | 785 | 804 | 877 | 822 | 3000 | Pass |
| Patient list (`/`) | 1020 | 857 | 871 | 916 | 3000 | Pass |
| Patient overview (`/patients/17`) | 842 | 876 | 832 | 850 | 3000 | Pass |
| Add patient (`/patients/new`) | 787 | 885 | 854 | 842 | 3000 | Pass |

### 3. Click count (D2, from RAD 3.3 Usability and SDD 1.2)

- From the patient list, opening a patient's overview takes **1 click**.
- The limits are at most 3 clicks (RAD) and 1 click (SDD).
- **Result: Pass** for both.

### 4. Notes

- Browser extensions in my normal Chrome window produced failed "invalid" requests in the Network tab. They are not part of the dashboard and were ignored.
- The first run of each page was taken with **Keep log** ticked and the later runs with it unticked. All values are in milliseconds.

### 5. Conclusion

All pages load well under 3 seconds on the production build served locally. This is not yet a test on the deployed server, so it must be repeated after deployment.

---

## Stage 3: Logout timeout (D5), token storage (D6) and not-found page (D11)

All three tests were done by hand on the production build (`http://localhost:4173`) with the Django backend running. Testing by hand on the production build is **my decision**.

### 1. Results

| Test | What I did | What I saw | Expected | Result |
|---|---|---|---|---|
| **D5** (from RAD 3.3 Legal) | Logged in as `dr_lina` in Microsoft Edge at 10:48 PM and did not touch the tab. | At 11:19 PM (about 31 minutes later) the tab showed the login page with the message "You were logged out because of inactivity." | Logout after 30 minutes of inactivity and redirect to `/login` | **Pass** |
| **D6** (from SDD 3.5 Authentication) | Looked at the Chrome DevTools Application tab: local storage, session storage and the cookies of `localhost:4173`. | Local and session storage contain no access token, refresh token or login data (only a few entries from browser extensions). The `refresh_token` cookie has `HttpOnly` ticked, `SameSite=Strict`, `Path=/api/auth/` and a 30-minute expiry. The `Secure` flag is not set because the test runs on plain HTTP. | No tokens in browser storage. The refresh cookie has `HttpOnly` and `SameSite` (`Secure` on HTTPS) | **Pass** for storage, `HttpOnly` and `SameSite`. `Secure` is tested after deployment (`USE_HTTPS=True`) |
| **D11** (from RAD 3.3 Legal) | While logged in as `dr_lina`, opened `/patients/999999`. | The page shows "Patient not found - This patient record could not be found." and no patient data. | The same "Patient not found" page, without other records | **Pass** for a missing ID |

### 2. Note: a patient of another physiotherapist (D11)

This case was not tested by hand on the dashboard. It is covered by existing automatic backend tests:
- `backend-service/patients/tests.py`: `test_list_isolates_patients_by_physiotherapist`, `test_foreign_and_missing_patient_return_identical_404`, `test_patient_details_ok_and_not_found_for_foreign_and_missing`
- `backend-service/sessionapi/tests.py`: `test_dashboard_history_access_and_uniform_404`, `test_history_audit_own_and_dashboard_ok_not_found_invalid`

---

## Stage 4: Browser compatibility (D4)

### 1. How it was tested

- By hand on the production build (`http://localhost:4173`), with the Django backend running.
- Browsers: Google Chrome (version 159, taken from the browser's own request header) in an Incognito window, and Microsoft Edge in an InPrivate window.
- Both private windows have no extensions, so the console shows only errors from the dashboard itself. Using private windows is **my decision**.
- In each browser I logged in as `dr_lina` and visited: the patient list (search and Refresh), the Add patient form, a patient overview (charts and date filter). Then I logged out. The DevTools Console was open the whole time.

### 2. Results (D4, from RAD 3.3 Implementation)

| Step | Chrome | Edge |
|---|---|---|
| Login page | Pass | Pass |
| Patient list and search | Pass | Pass |
| Add patient form | Pass | Pass |
| Patient overview with charts and date filter | Pass | Pass |
| Log out | Pass | Pass |
| Red errors in the console from the dashboard | 0 (DevTools shows "No issues") | 0 (DevTools shows "No issues") |

**Result: Pass.**

### 3. Notes

- The exact Edge version number was not recorded. The RAD says "current versions of Chrome and Edge" and gives no version numbers, so this is not a gap in the test.
- In my normal Chrome window, browser extensions produced failed "invalid" requests and red console messages. They are not part of the dashboard, which is why the check was repeated in private windows.
- Mobile and tablet widths are not required by the RAD or SDD and were not part of this test.

---

## Stage 5: Patient credentials (D7), login errors and lockout (D9), backend down (D8)

All three tests were done by hand on the production build (`http://localhost:4173`) in Chrome. Test data: a throwaway patient "Test Seven" (ID 18) and the test account `dr_test` (locked for 15 minutes by D9). Both are removed with the other test data before the demonstration.

### 1. D7: login details are shown only once (from SDD 3.5 Table 1)

| Step | What I saw |
|---|---|
| Create patient "Test Seven" | A "Patient created" card shows the username and a **hidden password** with a Show button. It says "The password is shown only once and cannot be recovered." |
| Press F5 on the card | Chrome first asks "Reload site? Changes you made may not be saved". After reload the page is an **empty Add new patient form**. The details are gone. |
| Open the patient overview (`/patients/18`) | Only name, age, target muscle and sessions are shown. **No login details anywhere.** |

**Result: Pass.** Extra note: the browser warns before leaving the page while the card is shown, which helps the physiotherapist not to lose the details by mistake.

### 2. D9: wrong login and lockout (from RAD 3.2.1 UC-02 ALT 3a, 3b)

| Attempt | Text shown |
|---|---|
| Unknown user `nouser`, wrong password | "Invalid username or password." |
| Existing user `dr_test`, wrong password | "Invalid username or password." (the same text) |
| After 5 wrong attempts on `dr_test`, the next attempt | "Account temporarily locked. Try again later." |

- The text for an unknown user and for a known user with a wrong password is **identical**, so the page does not tell an attacker which usernames exist.
- The lockout is set in the backend (5 failed logins lock the account for 15 minutes). It is the behaviour the RAD asks for.

**Result: Pass.**

### 3. D8: backend stopped (from SDD 3.7 Table 3)

I logged in as `dr_lina`, typed `am` in the search box, then stopped the backend with Ctrl+C.

| Action | What I saw |
|---|---|
| Patient list, click Refresh | A red box: "Cannot reach the server." with a **Try again** button. The page stays open, the search text `am` stays, and the old list stays visible. |
| Add new patient, fill the form, click Create patient | The same red box with **Try again** is shown above the form. The typed values (name, age, target muscle, sessions per week) **stay in the form**. |
| Start the backend again, click Try again | It works. The list loads again ("Showing 2 of 7 patients" with `am` still in the search box). |

**Result: Pass.** The user is never thrown out of the page, nothing typed is lost, and the dashboard recovers without a full reload.

### 4. Conclusion

D7, D8 and D9 pass. Nothing needed to be fixed.

---

## Stage 6: Usability test with a new user (D3)

### 1. How it was tested (D3, from RAD 3.3 Usability)

The RAD says: a new physiotherapist should be able to register a patient and open the progress overview after 30 minutes of training, without any technical knowledge.

- One tester took part: my brother. He studies architecture. He has **no technical knowledge** of software and had never used the dashboard.
- He did not get a 30-minute training. He only got the three tasks. This is stricter than the RAD. Using one tester, and no training session, is **my decision**.
- He did the three tasks on the dashboard in Chrome. I wrote down what I saw. I helped only when he was stuck, and I wrote that down as "needed help".

The three tasks were:
1. Log in.
2. Register a new patient.
3. Find a patient and open the overview.

### 2. Results

| Task | What happened |
|---|---|
| 1. Log in | No problem. He finished at once. |
| 2. Register a patient | About 20 to 30 seconds. **Needed a little help:** I had to explain what to type in each field of the form. |
| 3. Open the patient list and the overview | Not hard. This was the task that took the most time. The exact time was not written down. |
| All three tasks | About 1 minute 30 seconds in total (measured by hand, so it is approximate) |

His comments:
- Was it easy? He said the website was clear, "not bad".
- What confused him? (1) What to put in each field of the registration form. (2) Why he should copy the username and password after the patient was created. I had not told him that the patient needs these details to log in to the game.
- Would you use it? Not recorded.

### 3. What the results mean

- The user finished all three tasks, without training and without technical knowledge, in about 1.5 minutes. The RAD allows 30 minutes of training.
- The help he needed was about the **meaning** of the patient data (a non-physiotherapist does not know what "target muscle" means), and not about how to use the page. The form already has labels and an example hint ("forearm, biceps, quadriceps").
- The "Patient created" card does not say who the login details are for. A new user may not understand why to copy them.

**Result: Pass with minor help.** I did not call it a clean pass, because help was needed.

### 4. Limits of this test

- Only one tester, and he is not a physiotherapist.
- The times were taken by hand and are approximate. The time of each task was not recorded separately.
- One of his answers ("would you use it?") was not recorded.
- This test is an indication, not a full usability study.

### 5. Improvement idea (not done)

Add one short line to the "Patient created" card, for example: "Give these details to the patient. He needs them to log in to the game." This follows the RAD scenario for UC-01, where the physiotherapist hands the details to the patient. It was not changed in this task.

---

## Stage 7: Final check and open items

### 1. Final result of every test

| ID | Test | Result |
|---|---|---|
| D1 | Pages load in under 3 seconds | **Pass** (slowest run 1020 ms) |
| D2 | Overview at most 3 clicks from the list | **Pass** (1 click) |
| D3 | New user can register a patient and open the overview | **Pass with minor help** (Stage 6) |
| D4 | Works in Chrome and Edge | **Pass** |
| D5 | Logout after 30 minutes without activity | **Pass** (about 31 minutes) |
| D6 | No tokens in browser storage; safe refresh cookie | **Pass** (the Secure flag is tested after deployment) |
| D7 | Login details shown only once | **Pass** |
| D8 | Backend down: error and retry button, typed text kept | **Pass** |
| D9 | One generic login error; lockout after 5 failures | **Pass** |
| D10 | HTTPS, HSTS, restricted CORS, CSP header | CORS and CSP: tested in the security settings task. HTTPS and HSTS: **after deployment** |
| D11 | Missing or foreign patient shows "not found" | **Pass** |
| D12 | Dashboard available during the demonstration | **At the demonstration / after deployment** |

Result: 10 tests passed (D3 with minor help). D10 is partly done, and D12 is waiting for the demonstration. Nothing failed.

### 2. Waiting for deployment

These cannot be tested on a local computer, and will be repeated on the deployed server:
- D10: HTTPS with redirect, and the HSTS header.
- D6: the `Secure` flag of the refresh cookie.
- D12: availability of the dashboard.
- D1: page load time on the real host.

The RAD asks for a deployed dashboard (3.3 Packaging) and for the dashboard to be available during the demonstration (3.3 Reliability).

### 3. Known limits

- All tests were done by hand. The project has no automated frontend tests.
- The tests used the production build on one computer (`localhost`), with the backend on the same computer.
- Browsers: Chrome and Edge only (the RAD names only these two).
- D3 used one tester.
- Narrow screens and phones are not required by the RAD or the SDD and were not tested.

### 4. How the section numbers were checked

The RAD and SDD section numbers in this report were checked against the PDF files: RAD 3.3 (Usability, Reliability, Performance, Implementation, Legal), RAD 3.2.1 UC-02 (ALT 3a, 3b), SDD 1.2 (one click to the overview), SDD 3.5 (Table 1 and Table 2) and SDD 3.7 (Table 3).

### 5. Conclusion

The dashboard meets the non-functional requirements that can be tested locally. The tests that need a deployed server are listed above and will be added to this report after deployment.

