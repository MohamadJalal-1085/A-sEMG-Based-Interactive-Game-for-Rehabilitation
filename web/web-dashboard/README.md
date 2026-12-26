# Web Dashboard

React app for the physiotherapist. It is built with Vite and talks to the Backend Service.

## What it does

- Login for the physiotherapist
- Register a new patient and show the generated login details once
- List of the patients with weekly adherence, status and low-activity flag
- Patient details with the sessions (date, duration, score, peak force as a percent, status) and charts

## Run

    npm install
    npm run build

The Backend Service serves the built files from `dist/` at `http://127.0.0.1:8000/`.

For development:

    npm run dev

It opens on `http://localhost:5173` and needs the backend running on port 8000.

## Libraries

React, React Router, Axios, Recharts and Vite. The exact versions are in `package.json`.