# A sEMG Based Interactive Game for Rehabilitation

Graduation Design Project, Işık University (COMP/SOFT 4902/4912).

The system helps patients do muscle rehabilitation exercises by playing a game. A sensor measures the surface EMG (sEMG) signal of the muscle, and the patient controls the game with the muscle. After each session the game sends the results to a server. The physiotherapist uses a web dashboard to register patients and follow their progress remotely.

## Repository structure

| Folder | Content |
|---|---|
| `sensing-unit/` | Sensing Unit: analog front-end and ESP32 firmware |
| `game-application/` | Game Application: Unity game |
| `web/backend-service/` | Backend Service: Django REST API (login, patients, sessions, progress calculation, data access) |
| `web/web-dashboard/` | Web Dashboard: React app for the physiotherapist |
| `web/database/schema/` | PostgreSQL schema export (`schema.sql`) and its README |
| `web/docs/` | Documentation and task reports of the web part |
| `web/scripts/` | PowerShell test scripts for the backend (run them from the repository root) |

## How it works

1. The Sensing Unit reads and amplifies the muscle signal and sends it to the Game Application.
2. The patient plays the game with muscle contractions.
3. When a session ends, the game sends the result (date, duration, score, peak force, status) to the Backend Service.
4. The Backend Service saves it in the PostgreSQL database.
5. The physiotherapist logs in to the Web Dashboard to register patients, see their weekly adherence, and see their sessions.

## Run the web part locally (Windows, PowerShell)

Requirements: Python 3.14, PostgreSQL 17, Node.js and npm.

### 1. Database

Create an empty PostgreSQL database and a user for it (for example database `emg_rehab`, user `emg_app`). Choose your own password.

### 2. Backend Service

    cd web\backend-service
    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt

Copy `.env.example` to `.env` and set your own values. The file lists every variable. At least `SECRET_KEY`, `JWT_SIGNING_KEY` and the `DB_*` values must be filled in. The `.env` file is never committed.

    python manage.py migrate
    python manage.py createsuperuser

The superuser is the administrator. It opens the admin page at `/admin/`.

### 3. Web Dashboard

    cd web\web-dashboard
    npm install
    npm run build

The backend serves the built dashboard.

### 4. Start

    cd web\backend-service
    .\venv\Scripts\Activate.ps1
    python manage.py runserver

Open `http://127.0.0.1:8000/` in the browser. The API is under `/api/`. To connect the game to it, see "Run the game" below.

During development the dashboard can also run with `npm run dev` in `web\web-dashboard`. It opens on `http://localhost:5173`.

### Tests

    cd web\backend-service
    python manage.py test

The tests create a temporary database, so the database user needs the `CREATEDB` permission (`ALTER USER emg_app CREATEDB;`). The backend has 192 tests.

The non-functional test scripts in `web/scripts/` are described in `web/docs/`.

## Sensing Unit components (hardware)

Requirements: the components below, a breadboard with jumper wires, a USB cable, and the Arduino IDE with the ESP32 board package.

| Component | Value | Quantity | Label in the schematic |
|---|---|---|---|
| ESP32 development board | with Bluetooth Classic | 1 | U3 |
| Instrumentation amplifier | AD623 | 1 | U1 |
| Op-amp | MCP6002 | 1 | U2 |
| Resistor | 330 Ω | 1 | RG |
| Resistor | 2 kΩ | 1 | R3 |
| Resistor | 10 kΩ | 2 | R4, R5 |
| Resistor | 100 kΩ | 2 | R1, R2 |
| Capacitor (non-polar) | 0.22 µF | 5 | C1, C2, C3, C4, C5 |
| Capacitor (electrolytic) | 10 µF | 1 | C6 |
| Audio jack | 3.5 mm | 1 | J1 |
| Electrode cable | 3.5 mm, 3 leads | 1 | - |
| Electrode pads | - | 3 | - |

## Run the game (Unity, Windows)

Requirements: Unity Hub with Unity 6 (use the exact version written in `game-application/ProjectSettings/ProjectVersion.txt`), and the web part running (see above), because the patient has to log in before starting a game.

### 1. Download the project

On the GitHub page of this repository, choose **Code > Download ZIP** and extract it, or clone the repository with Git.

### 2. Open it in Unity

1. In Unity Hub, click **Add > Add project from disk** and select the `game-application` folder (the folder that contains `Assets`, `Packages` and `ProjectSettings`).
2. Open the project. The first import can take a few minutes.

### 3. Set the server address

Open `Assets/Scripts/Backend/BackendConfig.cs` and set `ServerUrl` to the address of the Backend Service. If it runs on the same computer, use `http://127.0.0.1:8000`.

### 4. Connect the Sensing Unit

1. Build the hardware connection by following the hardware schematic file in `sensing-unit/`.
2. Upload the code to the ESP32 using the Arduino IDE.
3. Connect the ESP32 with a USB cable, or pair `EMG-Sensor` over Bluetooth.
4. Find its COM port in Windows (for Bluetooth, use the port marked **Outgoing**).
5. In Unity, open `Assets/Scenes/MainMenu.unity`, select the object with the `EmgSerialSource` component and set **Port Name** to that COM port.
6. Close the Arduino Serial Monitor and any other program that uses the port.

### 5. Play

1. With `MainMenu` open, press **Play**.
2. Log in with a patient account that was registered in the Web Dashboard.
3. Click **Calibrate** and follow the instructions on the screen (relax, then 3 hard squeezes).
4. Choose **Parkour** or **Car Racing** and control the game with your muscle.

### Trying the games without the sensor

Open `Assets/Scenes/Parkour.unity` or `Assets/Scenes/CarRacing.unity` directly, press **Play**, and hold the **Space** key to simulate a muscle contraction. Start from `MainMenu` for a real session with login and calibration.

## Game Application and Sensing Unit

The Unity game is in `game-application/` and the hardware and firmware are in `sensing-unit/`. Their design and test results are described in the thesis and in the SDD.

## Security notes

- No real secrets are in this repository. `.env`, the virtual environment, `db.sqlite3`, `node_modules`, `dist` and `staticfiles` are ignored by Git.
- Passwords are stored only as hashes. Login is limited to 20 requests per minute per IP address, and an account is locked for 15 minutes after 5 failed logins.
- For the project demonstration the system runs on one local computer over HTTP. Deployment on a cloud server with HTTPS is future work.

## Team

| Name | Student number | Part |
|---|---|---|
| Mohamad Jalal Jumaah | 21SOFT1085 | Web: backend, dashboard, database |
| Ammar Mohammed Yahya Salem Azzan | 22COMP1048 | Hardware: Sensing Unit, signal processing |
| Kenan Aljabi | 21COMP1073 | Game Application (Unity) |

Supervisor: Ahmet Feyzi Ateş
