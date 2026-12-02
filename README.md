# Kaam workforce and hiring

A bilingual hiring and workforce management app with worker profiles, job postings, availability, hiring requests, and an operations dashboard. The browser app is served by a small Python standard-library server; records are stored in SQLite in `kaam.sqlite3`.

## Run locally

1. Install Python 3.9 or newer.
2. From this folder run `python server.py`.
3. Open http://127.0.0.1:8000.

The first run creates the database and sample worker/job records. Changes from the hiring flows and Manage dashboard are saved to SQLite. The app also retains a local browser copy so the UI remains usable while the server is unavailable.

## Main flows

- **Hire:** filter the worker directory and send a hiring request with employer name, callback number, and work notes.
- **Work:** create or edit a worker profile, manage availability, and review posted work.
- **Manage:** search workforce records, set availability, remove records, review open jobs, close jobs, and dispatch an available worker to an open job. Dispatches are retained in the requests table.
- **Hiring requests:** new requests show in the Manage tab inbox with a pending badge. When the dashboard is open, new requests pop up automatically. Open a request for employer contact, work notes, worker details, trade, area, rate, phone, worker record ID, timestamp, and status. Approve or decline requests from the detail pop-up. The dashboard checks the database every five seconds for requests created in another browser session.
- **Language:** switch between English and Hindi in the header.

## Jekyll theme

The GitHub Pages configuration uses the supported Cayman Jekyll theme, with Kaam's forest-green palette in `assets/css/style.scss`. The standalone app keeps its own responsive interface while Jekyll adds the theme stylesheet when Pages builds the site.

The `.github/workflows/pages.yml` workflow builds and deploys the Jekyll site on pushes to `main`. In the repository, choose **Settings → Pages → Build and deployment → GitHub Actions** to enable it. GitHub Pages publishes the static interface; it cannot run `server.py` or SQLite. For shared, persistent hiring requests, run the Python API on a Python-capable host and point the app at that API.

This is a local starter app. It has no user accounts or access control; add authentication and role permissions before exposing the admin dashboard beyond a trusted local environment.

