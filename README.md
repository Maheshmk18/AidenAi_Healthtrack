# HealthTrack

HealthTrack is a small patient symptom tracker built with FastAPI, MongoDB, and
a static HTML/CSS/JavaScript frontend.

## Requirements

- Python 3.10 or newer
- MongoDB running locally

## Setup

Create and activate a virtual environment, then install the dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The app reads MongoDB settings from a local `.env` file. Start by copying the
safe template, then open `.env` and set your values:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

```dotenv
MONGODB_URI=your-mongodb-connection-url
MONGODB_DATABASE=healthtrack
HEALTHTRACK_PATIENT_ID=patient-001
```

Replace the example URI with your MongoDB connection URL when ready. `.env` is
git-ignored; never commit connection strings or other secrets to the repository.
The setup command leaves an existing `.env` untouched. Environment variables
already set in the shell take precedence over `.env`.

The application stores symptom entries in the `symptom_logs` collection. It
uses one stable patient ID (`patient-001` by default), so no patient creation
step is needed. To use another ID, change `HEALTHTRACK_PATIENT_ID` in `.env`.
Keep the same ID between runs to continue viewing that patient's history.

## Use the application

1. Open <http://127.0.0.1:8000>. **Log a symptom** is the first sidebar view.
2. Record a symptom, select severity and timestamp, then save.
3. After saving, the app confirms the submission and opens **Symptom history**.
   You can use the sidebar to switch between the form and history at any time.
   Entries are listed oldest-first, with the latest at the bottom.
4. The history view includes the daily average severity chart for the last
   30 days.

The symptom endpoint responds with HTTP `201` and a confirmation `message` when
an entry is stored. Validation errors return HTTP `422` with field details.

The app has no authentication. Patient IDs identify records but do not protect
them. Use fictional data for demonstrations.

## Run

```powershell
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000> to add and review symptoms for the configured
patient. The interactive API documentation is available at
<http://127.0.0.1:8000/docs>.

## Tests

```powershell
python -m pytest
```

API tests use an in-memory collection substitute and do not require a running
MongoDB server. They cover creating and retrieving five logs with unique
timestamps for one patient, validation failures, and ascending timestamp order.

## Key decisions

- Keep request validation in Pydantic and database/API responsibilities in
  separate modules.
- Store timestamps as timezone-aware UTC values and return each patient's
  records oldest-first.
- Keep this as a single-patient tracker with one stable configured patient ID;
  omit patient registration and patient switching to keep the workflow focused.
- Use a small native SVG severity chart; no charting dependency is required.
- Use a small custom CSS component style inspired by shadcn/ui, with no frontend
  framework or component-library dependency; the sidebar can be collapsed.
- Render symptom descriptions through DOM text nodes, not HTML injection.
- This assessment demo has no authentication and is not suitable for real
  patient data.

## AI usage

AI tools used: **GitHub Copilot** and **Claude**.

They assisted with the project structure, FastAPI/Pydantic validation and
routes, MongoDB configuration, frontend HTML/CSS/JavaScript, tests, and
documentation. I reviewed and revised the generated work, including the
single-patient workflow, timestamp sorting and chart behavior, API and frontend
error handling, safe rendering of symptom text, and responsive UI.

I verified the project by running the automated test suite (28 tests passed),
checking the JavaScript syntax, and browser-testing the form, history, chart,
and sidebar behavior with mock API responses. A live MongoDB workflow still
needs to be verified with a configured MongoDB server.
