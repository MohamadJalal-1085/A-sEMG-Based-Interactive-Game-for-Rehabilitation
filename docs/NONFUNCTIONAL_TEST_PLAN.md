# Non-functional test plan and results (web part)

Source requirements: RAD section 3.3 and SDD sections 1.2 and 3.5. All numbers were measured on the local computer with the local database. They must be repeated on the deployed system.

| No | Requirement | Source | How it is tested | Result | Evidence | Status / When |
|---|---|---|---|---|---|---|
| 1 | Session upload within 5 s | RAD 3.3 Performance | scripts/test_nonfunctional_backend.ps1, check N1a (10 uploads timed) | PASS: min 129 ms, average 182.1 ms, max 220 ms (limit 5000 ms) | docs/evidence/nft-01-upload-time.png | Done locally; repeat after deployment |
| 2 | Dashboard pages load within 3 s | RAD 3.3 Performance | Browser DevTools (Network tab). API part by N1b to N1d | API part PASS: 150 to 170 ms. Page load: not tested yet | docs/evidence/nft-02-page-load.png | Waits for Patient Overview page |
| 3 | Passwords stored hashed (PBKDF2-SHA256) | SDD 3.5, RAD 3.3 Legal | scripts/test_nonfunctional_db_git.ps1, check N6 | PASS: patients 5 of 5, physiotherapists 2 of 2, admin 1 of 1 hashed; 0 plain | docs/evidence/nft-03-hashing.png | Done |
| 4 | Lockout after 5 failed logins for 15 min | SDD 3.5 | check N2 | PASS: 5 wrong logins gave 401, the 6th gave 429, the 7th with the correct password gave 429 | docs/evidence/nft-04-lockout.png | Done |
| 5 | Generic login error | SDD 3.5 | check N3 | PASS: unknown user and wrong password both gave 401 with the same message | docs/evidence/nft-05-generic-error.png | Done |
| 6 | Short-lived tokens (15 min); refresh cookie HttpOnly and SameSite | SDD 3.5 | check N4a, N4b | PASS: token life 900 s; cookie has HttpOnly and SameSite. Secure flag needs HTTPS | docs/evidence/nft-06-token-cookie.png | Done; Secure flag after deployment |
| 7 | No access to another user's data; "not found" for foreign records | SDD 3.5, RAD 3.3 Legal | scripts/test_session_api.ps1 checks 18 and 19; automated tests in patients and sessionapi | PASS: same 404 for missing and foreign patients; patient token gets 403 on dashboard history | docs/evidence/nft-07-access.png | Done |
| 8 | SQL injection blocked | SDD threat table | check N5 (6 attack inputs) | PASS: all gave 400, 401 or 404, no 500, history still returns 200 | docs/evidence/nft-08-sqli.png | Done |
| 9 | CORS limited, CSP header, HSTS | SDD threat table | Check response headers | Not tested yet (CSP not configured; Django check --deploy shows HSTS off) | docs/evidence/nft-09-headers.png | Waits for the Security settings card |
| 10 | HTTPS and HTTP redirect | SDD 3.5, RAD 3.3 Legal | Browser lock icon, HTTP to HTTPS redirect | Not tested yet | docs/evidence/nft-10-https.png | Waits for deployment |
| 11 | Automatic logout after 30 min of inactivity | RAD 3.3 Legal, SDD 3.5 | Dashboard test (feature already built) | Not tested yet | docs/evidence/nft-11-logout.png | Test in the dashboard non-functional card |
| 12 | Database not reachable from the internet; own limited account | SDD 3.5 | Port check on the server | Not tested yet | docs/evidence/nft-12-database.png | Waits for deployment |
| 13 | No secrets in Git | SDD 3.5 | check N7 | PASS: 0 forbidden files tracked, 0 in history, 9 paths ignored, SECRET_KEY and database login read from environment variables | docs/evidence/nft-13-git.png | Done |
| 14 | Patient progress reachable in at most 3 clicks | RAD 3.3 Usability | Count clicks from the patient list | Not tested yet | docs/evidence/nft-14-clicks.png | Waits for Patient Overview page |
| 15 | New physiotherapist registers a patient and opens the overview within 30 min of training | RAD 3.3 Usability | User test with a classmate, timed | Not tested yet | docs/evidence/nft-15-user-test.png | Waits for Patient Overview page |
| 16 | Works in Chrome and Edge | RAD 3.3 Implementation | Open every page in both browsers | Not tested yet | docs/evidence/nft-16-browsers.png | After Patient Overview page |
| 17 | Dashboard available during the demonstration | RAD 3.3 Reliability | Simple availability check | Not tested yet | docs/evidence/nft-17-availability.png | Waits for deployment |
| 18 | No session is lost (retry, pending sync) | RAD 3.3 Reliability, SDD 3.6 | 5 concurrency and retry tests and the 20-check script | Backend part PASS: same session is never saved twice; retry returns 200. Game part: not tested yet | docs/evidence/nft-18-retry.png | Game part waits for the game connection with Kenan |

## Notes
- The numbers above are from the local computer and are not final.
- Django `check --deploy` currently reports 5 warnings (HSTS, HTTPS redirect, secure session cookie, secure CSRF cookie, DEBUG on). They are the to-do list of the Security settings card.
- The game tests and the physiotherapist feedback tests belong to Work Package 6.