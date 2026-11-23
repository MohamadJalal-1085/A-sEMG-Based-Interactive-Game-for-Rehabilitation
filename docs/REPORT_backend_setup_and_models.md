# Report: Backend Setup and Database Models

**Date:** 19 November 2026  
**Task:** Finish Backend Setup (config/settings.py) + Database Models (data_access app)

---

## 1. Summary

### What was done

| Step | Status |
|---|---|
| `settings.py`: added `"data_access"` to `INSTALLED_APPS` | ✅ |
| `settings.py`: added `CORS_ALLOWED_ORIGINS` for the React dev server | ✅ |
| Created `data_access` Django app by hand (folder already existed) | ✅ |
| Created four models: Physiotherapist, Patient, Assignment, Session | ✅ |
| Added `set_password` / `check_password` to Physiotherapist and Patient | ✅ |
| Registered all four models in `admin.py` with password-hashing on save | ✅ |
| Generated migration `0001_initial.py` | ✅ |
| Applied migration to PostgreSQL | ✅ |
| Verified all four tables exist in the database | ✅ |
| Wrote tests in `data_access/tests.py` | ✅ |
| Ran tests | ⚠️ Failed — see below |

### What was NOT done

- **Tests could not run.** The `emg_app` database user does not have `CREATEDB` permission, so `python manage.py test` fails with *"permission denied to create database"*. The working rules say "do not change PostgreSQL users", so I did not fix this. See section 8 for how you can fix it yourself.
- No endpoints, serializers, URLs, JWT/auth logic, or login logic were written (as instructed).
- No packages were installed.
- No git commands that change anything were run.
- `createsuperuser` was not run (as instructed).

---

## 2. Files created or edited

### Edited: `backend-service/config/settings.py`

Two changes were made to the existing file:

**Change 1 — Added `"data_access"` to INSTALLED_APPS (line 44):**

```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    "rest_framework",
    "corsheaders",
    "data_access",  # Our app: holds all database models (Data Access layer)
]
```

**Change 2 — Added CORS_ALLOWED_ORIGINS (between MIDDLEWARE and ROOT_URLCONF):**

```python
# --- CORS ---
# Allow the React dev server to make requests to this API during development.
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

ROOT_URLCONF = 'config.urls'
```

> [!NOTE]
> The rest of `settings.py` was already correct from a previous session: `environ` import, `.env` reading, `SECRET_KEY`/`DEBUG`/`ALLOWED_HOSTS` from env, `rest_framework` and `corsheaders` in `INSTALLED_APPS`, `CorsMiddleware` first in `MIDDLEWARE`, and `DATABASES` configured for PostgreSQL.

### Created: `backend-service/data_access/__init__.py`

```python
# (empty file — tells Python this folder is a package)
```

### Created: `backend-service/data_access/apps.py`

```python
from django.apps import AppConfig


class DataAccessConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    # This name must match the string in INSTALLED_APPS.
    name = "data_access"
```

### Created: `backend-service/data_access/models.py`

```python
"""
Data Access layer — database models.

These four models mirror the database schema in PROJECT_CONTEXT.md section 5.
Only this app talks directly to the database; every other component goes
through these models (or managers/querysets we add later).
"""

from django.db import models
from django.contrib.auth.hashers import make_password, check_password


# ---------------------------------------------------------------------------
# Physiotherapist
# ---------------------------------------------------------------------------
class Physiotherapist(models.Model):
    """
    A physiotherapist account.

    Accounts are created by the dev team through the Django admin, never
    through the app's public API (see PROJECT_CONTEXT.md section 6).
    """

    physio_id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=150, unique=True)

    # Stores a PBKDF2 hash, never the raw password.
    password = models.CharField(max_length=255)

    full_name = models.CharField(max_length=255)

    # --- Brute-force protection fields (used later by the auth layer) ---
    failed_attempts = models.IntegerField(default=0)
    # null = not locked; a future datetime = locked until that moment.
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "physiotherapist"

    def __str__(self):
        return self.username

    # -- Password helpers (no login logic here, just hashing) --

    def set_password(self, raw):
        """Hash *raw* and store the result in self.password."""
        self.password = make_password(raw)

    def check_password(self, raw):
        """Return True if *raw* matches the stored hash."""
        return check_password(raw, self.password)


# ---------------------------------------------------------------------------
# Patient
# ---------------------------------------------------------------------------
class Patient(models.Model):
    """
    A patient registered by a physiotherapist.

    The system generates the username and a random password, shown once
    (see PROJECT_CONTEXT.md section 6).
    """

    patient_id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=150, unique=True)

    # Stores a PBKDF2 hash, never the raw password.
    password = models.CharField(max_length=255)

    name = models.CharField(max_length=255)
    age = models.IntegerField()
    target_muscle = models.CharField(max_length=100)
    sessions_per_week = models.IntegerField()

    # Optional extra info a physio can write when registering the patient.
    notes = models.TextField(blank=True, default="")

    # --- Brute-force protection fields ---
    failed_attempts = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "patient"

    def __str__(self):
        return self.username

    def set_password(self, raw):
        """Hash *raw* and store the result in self.password."""
        self.password = make_password(raw)

    def check_password(self, raw):
        """Return True if *raw* matches the stored hash."""
        return check_password(raw, self.password)


# ---------------------------------------------------------------------------
# Assignment
# ---------------------------------------------------------------------------
class Assignment(models.Model):
    """
    Links one patient to exactly one physiotherapist.

    The patient field is the primary key (OneToOneField), so each patient
    can appear only once — enforcing the "one physio per patient" rule.
    """

    patient = models.OneToOneField(
        Patient,
        primary_key=True,
        db_column="patient_id",   # Matches the SDD column name.
        on_delete=models.CASCADE,  # If the patient is deleted, remove the assignment.
    )
    physiotherapist = models.ForeignKey(
        Physiotherapist,
        db_column="physio_id",    # Matches the SDD column name.
        on_delete=models.PROTECT,  # Cannot delete a physio who still has patients.
    )
    # Automatically set to the moment the row is created.
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "assignment"

    def __str__(self):
        return f"{self.patient} → {self.physiotherapist}"


# ---------------------------------------------------------------------------
# Session
# ---------------------------------------------------------------------------
class Session(models.Model):
    """
    A single rehabilitation game session uploaded by the game application.

    The game creates session_id when a session starts and sends it with
    the upload.  Using it as PK means a repeated upload (after a network
    failure) will not create a duplicate row — it will hit an IntegrityError
    instead, which the API layer will catch later.
    """

    # The game creates this id, so we accept it as-is (BigIntegerField).
    session_id = models.BigIntegerField(primary_key=True)

    patient = models.ForeignKey(
        Patient,
        db_column="patient_id",
        on_delete=models.PROTECT,  # Cannot delete a patient who has sessions.
    )

    date_time = models.DateTimeField()           # When the session happened.
    duration_seconds = models.IntegerField()      # How long the session lasted.
    score = models.IntegerField()                 # Game score.
    peak_force = models.FloatField()              # Highest EMG force reading.

    # Only two valid values; we store the full word so the database is readable.
    STATUS_CHOICES = [
        ("completed", "Completed"),
        ("stopped_early", "Stopped Early"),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)

    # Automatically set when the row is first saved (upload time).
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "session"
        # Speed up "show sessions for this patient ordered by date" queries.
        indexes = [
            models.Index(
                fields=["patient", "date_time"],
                name="idx_session_patient_date",
            ),
        ]

    def __str__(self):
        return f"Session {self.session_id} ({self.status})"
```

### Created: `backend-service/data_access/admin.py`

```python
"""
Django admin registrations for the Data Access models.

The admin is how the dev team creates physiotherapist accounts
(see PROJECT_CONTEXT.md section 6).  When saving a Physiotherapist
or Patient through the admin, we hash the password if it was entered
as plain text, so the team can type a password in the admin form
without worrying about hashing.
"""

from django.contrib import admin
from django.contrib.auth.hashers import identify_hasher

from .models import Physiotherapist, Patient, Assignment, Session


def _is_already_hashed(value):
    """
    Return True if *value* looks like a Django password hash.

    Django hashes start with an algorithm prefix like "pbkdf2_sha256$".
    identify_hasher() will raise ValueError if the string is not a hash.
    """
    try:
        identify_hasher(value)
        return True
    except ValueError:
        return False


class PhysiotherapistAdmin(admin.ModelAdmin):
    # Hide the raw hash in the list; show username and full_name instead.
    list_display = ("physio_id", "username", "full_name")

    def save_model(self, request, obj, form, change):
        # Hash the password only if the user typed a new plain-text password.
        if not _is_already_hashed(obj.password):
            obj.set_password(obj.password)
        super().save_model(request, obj, form, change)


class PatientAdmin(admin.ModelAdmin):
    list_display = ("patient_id", "username", "name", "target_muscle")

    def save_model(self, request, obj, form, change):
        if not _is_already_hashed(obj.password):
            obj.set_password(obj.password)
        super().save_model(request, obj, form, change)


# Register all four models so they appear in the Django admin panel.
admin.site.register(Physiotherapist, PhysiotherapistAdmin)
admin.site.register(Patient, PatientAdmin)
admin.site.register(Assignment)
admin.site.register(Session)
```

### Created: `backend-service/data_access/tests.py`

```python
"""
Tests for the data_access models.

These tests verify:
1. Physiotherapist and Patient passwords are stored hashed, not plain text.
2. Assignment enforces one-physio-per-patient (unique patient PK).
3. Session can be saved with both valid status values.
"""

from django.test import TestCase
from django.db import IntegrityError
from django.utils import timezone

from .models import Physiotherapist, Patient, Assignment, Session


class PhysiotherapistPasswordTest(TestCase):
    """Verify that set_password stores a hash, and check_password works."""

    def test_password_is_hashed(self):
        physio = Physiotherapist.objects.create(
            username="dr_smith",
            password="temporary",  # will be overwritten
            full_name="Dr. Smith",
        )
        raw = "Secret123!"
        physio.set_password(raw)
        physio.save()

        physio.refresh_from_db()

        # The stored value must NOT be the raw password.
        self.assertNotEqual(physio.password, raw)
        # But check_password should still match.
        self.assertTrue(physio.check_password(raw))
        # And a wrong password should not match.
        self.assertFalse(physio.check_password("wrong"))


class PatientPasswordTest(TestCase):
    """Verify that set_password stores a hash, and check_password works."""

    def test_password_is_hashed(self):
        patient = Patient.objects.create(
            username="patient_001",
            password="temporary",
            name="Alice",
            age=30,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        raw = "PatientPass!"
        patient.set_password(raw)
        patient.save()

        patient.refresh_from_db()

        self.assertNotEqual(patient.password, raw)
        self.assertTrue(patient.check_password(raw))
        self.assertFalse(patient.check_password("wrong"))


class AssignmentUniquenessTest(TestCase):
    """Each patient can only be assigned to one physiotherapist."""

    def setUp(self):
        self.physio1 = Physiotherapist.objects.create(
            username="physio_a", password="x", full_name="A"
        )
        self.physio2 = Physiotherapist.objects.create(
            username="physio_b", password="x", full_name="B"
        )
        self.patient = Patient.objects.create(
            username="p1", password="x", name="Bob",
            age=25, target_muscle="quads", sessions_per_week=2,
        )

    def test_assignment_created(self):
        """A single assignment should work fine."""
        assignment = Assignment.objects.create(
            patient=self.patient, physiotherapist=self.physio1,
        )
        self.assertEqual(assignment.patient_id, self.patient.pk)

    def test_duplicate_assignment_fails(self):
        """Creating a second assignment for the same patient must fail."""
        Assignment.objects.create(
            patient=self.patient, physiotherapist=self.physio1,
        )
        with self.assertRaises(IntegrityError):
            # Attempting to assign the same patient to another physio
            # should violate the PK constraint.
            Assignment.objects.create(
                patient=self.patient, physiotherapist=self.physio2,
            )


class SessionStatusTest(TestCase):
    """Sessions can be saved with status 'completed' or 'stopped_early'."""

    def setUp(self):
        self.patient = Patient.objects.create(
            username="p2", password="x", name="Carol",
            age=40, target_muscle="deltoid", sessions_per_week=4,
        )

    def _create_session(self, session_id, status):
        """Helper: create a session with the given id and status."""
        return Session.objects.create(
            session_id=session_id,
            patient=self.patient,
            date_time=timezone.now(),
            duration_seconds=120,
            score=85,
            peak_force=12.5,
            status=status,
        )

    def test_completed_session(self):
        s = self._create_session(1001, "completed")
        s.refresh_from_db()
        self.assertEqual(s.status, "completed")

    def test_stopped_early_session(self):
        s = self._create_session(1002, "stopped_early")
        s.refresh_from_db()
        self.assertEqual(s.status, "stopped_early")
```

### Created: `backend-service/data_access/migrations/__init__.py`

```python
# (empty file)
```

### Auto-generated: `backend-service/data_access/migrations/0001_initial.py`

This was auto-generated by `python manage.py makemigrations data_access`. It creates the four tables with all the fields and the composite index on `(patient, date_time)` in the session table. See the file directly for the full content.

---

## 3. Commands and output

### `python manage.py check`

```
System check identified no issues (0 silenced).
```

### `python manage.py startapp data_access data_access`

```
CommandError: 'data_access' conflicts with the name of an existing Python module
and cannot be used as an app name. Please try another name.
```

> This was expected — the folder already existed. The app files were created by hand instead.

### `python manage.py makemigrations data_access`

```
Migrations for 'data_access':
  data_access\migrations\0001_initial.py
    + Create model Patient
    + Create model Physiotherapist
    + Create model Assignment
    + Create model Session
```

### `python manage.py migrate`

```
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, data_access, sessions
Running migrations:
  Applying data_access.0001_initial... OK
```

### Table verification (temporary script)

```
Tables found: ['assignment', 'patient', 'physiotherapist', 'session']
All 4 present: True
```

### `python manage.py test data_access -v 2`

```
Creating test database for alias 'default' ('test_emg_rehab')...
Got an error creating the test database: permission denied to create database
```

> The `emg_app` user does not have CREATEDB privilege. See section 8 for how to fix this.

---

## 4. How it works

### Changes in `settings.py`

| Setting | What it does |
|---|---|
| `"data_access"` in `INSTALLED_APPS` | Tells Django to look for models, migrations, and admin registrations inside the `data_access` folder. Without this, Django would ignore the app completely. |
| `CORS_ALLOWED_ORIGINS` | A whitelist of web origins that are allowed to call this API. During development, the React app runs on `localhost:5173` (Vite's default port). Without this, the browser would block the React app from talking to Django ("CORS error"). We list both `localhost` and `127.0.0.1` because they are technically different origins. |

### Models explained

#### Physiotherapist

| Field | Type | Why |
|---|---|---|
| `physio_id` | AutoField (PK) | Auto-incrementing integer. Using `AutoField` instead of Django's default `BigAutoField` because the SDD says `int`. There will be very few physiotherapists, so a 32-bit int is plenty. |
| `username` | CharField, unique | The login name. `unique=True` adds a database-level constraint so no two physios can have the same username. |
| `password` | CharField(255) | Stores a **hash**, never the raw password. 255 chars is enough for PBKDF2 hashes (they are about 130 chars). |
| `full_name` | CharField | Display name (e.g. "Dr. Sarah Smith"). |
| `failed_attempts` | IntegerField, default 0 | Counts consecutive failed login attempts. The auth layer (built later) will check this before allowing login. |
| `locked_until` | DateTimeField, null/blank | If set to a future time, the account is locked. `null` means "not locked". |

**Methods:** `set_password(raw)` uses Django's `make_password()` to hash the password with PBKDF2 and store it. `check_password(raw)` uses Django's `check_password()` to compare a raw password against the stored hash. These methods do NOT log the user in — they just handle hashing.

#### Patient

Same structure as Physiotherapist, plus:

| Field | Type | Why |
|---|---|---|
| `age` | IntegerField | Patient's age. |
| `target_muscle` | CharField | Which muscle the patient is exercising (e.g. "biceps"). |
| `sessions_per_week` | IntegerField | How many sessions per week the physio prescribes. Used later to calculate weekly adherence (actual / planned). |
| `notes` | TextField, blank | Optional free-text notes. `blank=True` means Django forms accept an empty value. `default=""` means the database column has a default. |

#### Assignment

| Field | Type | Why |
|---|---|---|
| `patient` | OneToOneField(Patient), PK | This is **both** the primary key and a foreign key to Patient. `OneToOneField` means each patient can appear in this table **at most once**, enforcing "one physio per patient". Using it as PK means the column is called `patient_id` and there is no extra `id` column. |
| `physiotherapist` | ForeignKey(Physiotherapist) | Points to the physio who manages this patient. `PROTECT` prevents deleting a physio who still has patients assigned. |
| `assigned_at` | DateTimeField, auto_now_add | Automatically records when the assignment was created. `auto_now_add=True` means Django sets this field to `timezone.now()` when the row is first saved, and it cannot be changed afterwards. |

**Why CASCADE on patient but PROTECT on physiotherapist?** If a patient record is deleted, the assignment is meaningless — delete it too (CASCADE). But if someone tries to delete a physiotherapist who still has patients, that is a mistake — block it (PROTECT) so we do not lose the link.

#### Session

| Field | Type | Why |
|---|---|---|
| `session_id` | BigIntegerField, PK | The game creates this ID, not the database. Using `BigIntegerField` (64-bit) gives the game plenty of room. Making it the PK means that if the game uploads the same session twice (e.g. after a network failure), the second insert hits an `IntegrityError` instead of creating a duplicate. |
| `patient` | ForeignKey(Patient), PROTECT | Links the session to a patient. PROTECT prevents deleting a patient who has sessions (we would lose medical data). |
| `date_time` | DateTimeField | When the session happened (set by the game). |
| `duration_seconds` | IntegerField | How long the session lasted, in seconds. |
| `score` | IntegerField | The game score. |
| `peak_force` | FloatField | The highest EMG force reading during the session. |
| `status` | CharField with choices | Either `"completed"` or `"stopped_early"`. Using `choices` means Django validates the value in forms and serializers. The database stores the actual string so it is human-readable if you query it directly. |
| `uploaded_at` | DateTimeField, auto_now_add | When the backend received the upload. Different from `date_time` (when the session happened). |

**Index on (patient, date_time):** The dashboard will frequently show "all sessions for patient X, ordered by date". A composite index makes this query fast: PostgreSQL can find the right patient and walk the dates in order without scanning the whole table.

### Admin setup

The `admin.py` file registers all four models so they show up in Django's built-in admin panel (at `/admin/`). For Physiotherapist and Patient, the `save_model` method checks whether the password field contains a raw password or an already-hashed value. If it is raw (e.g. the admin typed "mypassword123"), it hashes it before saving. This way, the dev team can create physio accounts from the admin form by typing a plain password, and it gets stored securely.

The `_is_already_hashed()` helper uses Django's `identify_hasher()`. Django hashes always start with an algorithm prefix like `pbkdf2_sha256$...`. If `identify_hasher()` can parse it, the value is already a hash. If not, it is raw text that needs hashing.

---

## 5. Decisions, assumptions, and risks

### Deviation from the SDD: `status` values

The SDD says the status values are `"completed"` and `"stopped early"` (with a space). I used `"stopped_early"` (with an underscore) instead because:

- Spaces in database values cause problems in URLs and JSON parsing.
- It is a common convention to use underscores in choice values.
- The human-readable display name is still `"Stopped Early"` (with a space), shown in forms and the admin.

> [!IMPORTANT]
> **Tell Ammar and Kenan** to use `"stopped_early"` (underscore, no space) when the game uploads a session. If they already used `"stopped early"`, we need to agree on one format.

### Session ID collision risk

**Can `session_id` values from the game collide between different patients?**

**Yes, this is risky.** The `session_id` is a primary key, so it must be unique **across all patients**, not just within one patient. If the game generates IDs using a simple counter (1, 2, 3…) independently on each patient's PC, then patient A's session 1 and patient B's session 1 would collide.

**Safer alternatives (not implemented — just suggestions):**

1. **Composite primary key:** Use `(patient_id, session_id)` as the PK. Django does not natively support composite PKs, but you could make `session_id` a regular field (not PK), add `unique_together = [("patient", "session_id")]`, and let Django create a separate auto `id` column as PK.
2. **Timestamp-based ID:** Have the game generate `session_id` as a Unix timestamp in milliseconds (e.g. `1732492800000`). Collisions are very unlikely unless two patients start at the exact same millisecond.
3. **UUID:** Use a UUID as the session ID. Practically collision-free, but longer and harder to read.

**Recommendation:** Ask Ammar and Kenan how the game generates `session_id`. If it is a simple counter, switch to option 1 or 2 before the first real upload.

### `emg_app` user does not have CREATEDB

Django's test runner needs to create a temporary test database (`test_emg_rehab`). The `emg_app` PostgreSQL user does not have this permission. This is expected — it is a restricted user. See section 8 for how to grant it temporarily.

### `notes` field default

The SDD does not specify a default for `notes`. I used `default=""` (empty string) so that the field is not required when creating a Patient, which matches the UI mockup (notes is an optional field on the "Add New Patient" form).

### Password field length

I used `max_length=255` for the password field. Django's PBKDF2 hash is about 130 characters long. 255 gives plenty of room if the hashing algorithm changes in the future.

---

## 6. Commands to check the result yourself

Open PowerShell, then:

```powershell
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1

# 1. Run Django system check
python manage.py check

# 2. Verify migrations are up to date (should say "No changes detected")
python manage.py makemigrations --check

# 3. Verify tables exist in the database
python manage.py dbshell
# Then in the psql prompt:
#   \dt physiotherapist
#   \dt patient
#   \dt assignment
#   \dt session
#   \q

# 4. Run tests (after granting CREATEDB — see section 8)
python manage.py test data_access -v 2

# 5. Start the dev server and check the admin at http://127.0.0.1:8000/admin/
python manage.py createsuperuser
python manage.py runserver
```

---

## 7. How to undo these changes

### Undo the migration (removes the four tables from PostgreSQL)

```powershell
cd C:\Projects\emg-rehab-dashboard\backend-service
.\venv\Scripts\Activate.ps1
python manage.py migrate data_access zero
```

### Restore `settings.py`

Remove `"data_access",` from `INSTALLED_APPS` and remove the `CORS_ALLOWED_ORIGINS` block.

### Delete the app files

```powershell
# Delete everything except .gitkeep
Get-ChildItem backend-service\data_access -Exclude .gitkeep -Recurse | Remove-Item -Recurse -Force
```

Or if you use git:

```powershell
git checkout -- backend-service/config/settings.py
git clean -fd backend-service/data_access/
```

---

## 8. Fix for the test database permission

> [!WARNING]
> This changes a PostgreSQL user privilege. Only do this on your development machine.

Open PowerShell **as administrator** (or use pgAdmin):

```powershell
psql -U postgres
```

Then in the psql prompt:

```sql
ALTER USER emg_app CREATEDB;
\q
```

Now `python manage.py test` will be able to create the temporary `test_emg_rehab` database. After tests pass, you can revoke it if you want:

```sql
ALTER USER emg_app NOCREATEDB;
```


---

## 9. Verification (19 November 2026, 12:00)

### Step 1: settings.py review

| Check | Line(s) | Result |
|---|---|---|
| `SECRET_KEY` from env | L25: `SECRET_KEY = env("SECRET_KEY")` | ✅ Yes |
| `DEBUG` from env (bool, default False) | L28: `DEBUG = env.bool("DEBUG", default=False)` | ✅ Yes |
| `ALLOWED_HOSTS` from env (list) | L30: `ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])` | ✅ Yes |
| `DATABASES` PostgreSQL engine + env values | L88–97: engine `django.db.backends.postgresql`, all 5 values via `env()` | ✅ Yes |
| `"rest_framework"` in `INSTALLED_APPS` | L42 | ✅ Yes |
| `"corsheaders"` in `INSTALLED_APPS` | L43 | ✅ Yes |
| `"data_access"` in `INSTALLED_APPS` | L44 | ✅ Yes |
| `CorsMiddleware` is **first** in `MIDDLEWARE` | L48 | ✅ Yes |

**Nothing was wrong. No fixes needed.**

### Step 2: `python manage.py check`

```
System check identified no issues (0 silenced).
```

### Step 2: `python manage.py makemigrations --check`

```
No changes detected
```

(Exit code 0 — migrations are up to date with the models.)

### Step 3: `python manage.py test data_access -v 2` (original 6 tests)

```
Creating test database for alias 'default' ('test_emg_rehab')...
Found 6 test(s).
Operations to perform:
  Synchronize unmigrated apps: corsheaders, messages, rest_framework, staticfiles
  Apply all migrations: admin, auth, contenttypes, data_access, sessions
...
Running migrations:
  Applying data_access.0001_initial... OK
  ...
test_assignment_created (data_access.tests.AssignmentUniquenessTest.test_assignment_created)
A single assignment should work fine. ... ok
test_duplicate_assignment_fails (data_access.tests.AssignmentUniquenessTest.test_duplicate_assignment_fails)
Creating a second assignment for the same patient must fail. ... ok
test_password_is_hashed (data_access.tests.PatientPasswordTest.test_password_is_hashed) ... ok
test_password_is_hashed (data_access.tests.PhysiotherapistPasswordTest.test_password_is_hashed) ... ok
test_completed_session (data_access.tests.SessionStatusTest.test_completed_session) ... ok
test_stopped_early_session (data_access.tests.SessionStatusTest.test_stopped_early_session) ... ok

----------------------------------------------------------------------
Ran 6 tests in 2.535s

OK
Destroying test database for alias 'default' ('test_emg_rehab')...
```

**All 6 original tests passed. No fixes needed.**

### Step 4: Added admin password-hashing tests

Four new tests were added to `backend-service/data_access/tests.py`:

- `PhysiotherapistAdminPasswordTest.test_admin_hashes_plain_password` — saves a physio with a plain-text password through `PhysiotherapistAdmin.save_model()`, then verifies the stored value is a hash and `check_password` works.
- `PhysiotherapistAdminPasswordTest.test_admin_does_not_double_hash` — pre-hashes a password with `make_password()`, saves through the admin, and verifies the stored hash is byte-for-byte identical (not re-hashed).
- `PatientAdminPasswordTest.test_admin_hashes_plain_password` — same as above, for Patient.
- `PatientAdminPasswordTest.test_admin_does_not_double_hash` — same as above, for Patient.

### Step 4: `python manage.py test data_access -v 2` (all 10 tests)

```
Creating test database for alias 'default' ('test_emg_rehab')...
Found 10 test(s).
...
test_assignment_created (data_access.tests.AssignmentUniquenessTest.test_assignment_created)
A single assignment should work fine. ... ok
test_duplicate_assignment_fails (data_access.tests.AssignmentUniquenessTest.test_duplicate_assignment_fails)
Creating a second assignment for the same patient must fail. ... ok
test_admin_does_not_double_hash (data_access.tests.PatientAdminPasswordTest.test_admin_does_not_double_hash)
Already-hashed password is left untouched by the admin. ... ok
test_admin_hashes_plain_password (data_access.tests.PatientAdminPasswordTest.test_admin_hashes_plain_password)
Plain-text password saved through the admin is hashed. ... ok
test_password_is_hashed (data_access.tests.PatientPasswordTest.test_password_is_hashed) ... ok
test_admin_does_not_double_hash (data_access.tests.PhysiotherapistAdminPasswordTest.test_admin_does_not_double_hash)
If the password field already holds a hash (e.g. editing a ... ok
test_admin_hashes_plain_password (data_access.tests.PhysiotherapistAdminPasswordTest.test_admin_hashes_plain_password)
When a plain-text password is saved through the admin, ... ok
test_password_is_hashed (data_access.tests.PhysiotherapistPasswordTest.test_password_is_hashed) ... ok
test_completed_session (data_access.tests.SessionStatusTest.test_completed_session) ... ok
test_stopped_early_session (data_access.tests.SessionStatusTest.test_stopped_early_session) ... ok

----------------------------------------------------------------------
Ran 10 tests in 5.846s

OK
Destroying test database for alias 'default' ('test_emg_rehab')...
```

**All 10 tests passed.**

### Files changed during verification

Only one file was edited:

**`backend-service/data_access/tests.py`** — two changes:

**Change 1: Added imports (top of file)**

```python
from django.test import TestCase
from django.db import IntegrityError
from django.utils import timezone
from django.contrib.admin.sites import AdminSite          # NEW
from django.contrib.auth.hashers import make_password, identify_hasher  # NEW

from .models import Physiotherapist, Patient, Assignment, Session
from .admin import PhysiotherapistAdmin, PatientAdmin      # NEW
```

**Change 2: Appended four test methods in two new classes (end of file)**

```python
# ---------------------------------------------------------------------------
# Admin password-hashing tests
# ---------------------------------------------------------------------------

class PhysiotherapistAdminPasswordTest(TestCase):
    """Verify that PhysiotherapistAdmin hashes plain passwords and
    does NOT double-hash a value that is already a hash."""

    def setUp(self):
        # Build the admin class the same way Django does internally.
        self.admin = PhysiotherapistAdmin(Physiotherapist, AdminSite())

    def test_admin_hashes_plain_password(self):
        """When a plain-text password is saved through the admin,
        it should be stored as a hash, not as the raw string."""
        obj = Physiotherapist(
            username="admin_physio_1",
            password="PlainTextPass!",   # <-- not hashed yet
            full_name="Test Physio",
        )
        # save_model is what the admin calls when the user clicks Save.
        # request, form, change are not used by our override for hashing,
        # so we can pass None/False safely.
        self.admin.save_model(request=None, obj=obj, form=None, change=False)

        obj.refresh_from_db()
        # The stored value must be a valid hash, not the raw password.
        self.assertNotEqual(obj.password, "PlainTextPass!")
        self.assertTrue(obj.check_password("PlainTextPass!"))

    def test_admin_does_not_double_hash(self):
        """If the password field already holds a hash (e.g. editing a
        different field), save_model must NOT hash it again."""
        # Pre-hash the password ourselves.
        already_hashed = make_password("OriginalPass!")
        obj = Physiotherapist(
            username="admin_physio_2",
            password=already_hashed,
            full_name="Test Physio 2",
        )
        self.admin.save_model(request=None, obj=obj, form=None, change=True)

        obj.refresh_from_db()
        # The stored hash should be identical to what we put in —
        # it must NOT have been hashed a second time.
        self.assertEqual(obj.password, already_hashed)
        # And the original raw password must still verify correctly.
        self.assertTrue(obj.check_password("OriginalPass!"))


class PatientAdminPasswordTest(TestCase):
    """Verify that PatientAdmin hashes plain passwords and
    does NOT double-hash a value that is already a hash."""

    def setUp(self):
        self.admin = PatientAdmin(Patient, AdminSite())

    def test_admin_hashes_plain_password(self):
        """Plain-text password saved through the admin is hashed."""
        obj = Patient(
            username="admin_patient_1",
            password="PatientPlain!",
            name="Test Patient",
            age=28,
            target_muscle="biceps",
            sessions_per_week=3,
        )
        self.admin.save_model(request=None, obj=obj, form=None, change=False)

        obj.refresh_from_db()
        self.assertNotEqual(obj.password, "PatientPlain!")
        self.assertTrue(obj.check_password("PatientPlain!"))

    def test_admin_does_not_double_hash(self):
        """Already-hashed password is left untouched by the admin."""
        already_hashed = make_password("PatientOriginal!")
        obj = Patient(
            username="admin_patient_2",
            password=already_hashed,
            name="Test Patient 2",
            age=35,
            target_muscle="quads",
            sessions_per_week=2,
        )
        self.admin.save_model(request=None, obj=obj, form=None, change=True)

        obj.refresh_from_db()
        self.assertEqual(obj.password, already_hashed)
        self.assertTrue(obj.check_password("PatientOriginal!"))
```
