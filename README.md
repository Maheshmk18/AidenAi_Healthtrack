# HealthTrack

A single-patient symptom tracker built with FastAPI, MongoDB, and a static
HTML/CSS/JavaScript frontend. Patients can record symptoms, review entries in
timestamp order, and view average daily severity over the last 30 days.

## Features

- Record symptom descriptions, severity from 1 to 10, and occurrence time.
- Validate symptom input with Pydantic before storage.
- View the configured patient's history from oldest to newest.
- Visualize daily average severity over the last 30 days.
- Display submission and loading errors in the browser.
- Configure MongoDB and the patient identifier through environment settings.

## Requirements

- Python 3.10 or newer
- MongoDB, running locally or available through a MongoDB connection URL

## Setup

From the repository root, create and activate a virtual environment and install
the dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create an empty `.env` file :

Add the following settings to `.env` (preserve any existing settings):

```dotenv
MONGODB_URI=your-mongodb-connection-url
MONGODB_DATABASE=healthtrack
```

## Run

Start the application from the repository root:

```powershell
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000> in a browser. FastAPI's interactive API
documentation is available at <http://127.0.0.1:8000/docs>.

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/patient` | Return the configured patient ID. |
| `POST` | `/api/symptoms` | Validate and store a symptom log. |
| `GET` | `/api/patients/{patient_id}/symptoms` | Return that patient's logs, oldest first. |

Successful symptom submissions return HTTP `201` and a confirmation message.
Invalid request data returns HTTP `422`. If symptom storage is unavailable, the
API returns HTTP `503`.

## Tests

Run the automated test suite:

```powershell
python -m pytest -v
```

The tests use an in-memory collection substitute and do not require a live
MongoDB server. They cover schema validation, API success and failure cases,
five symptom entries with unique timestamps and ascending retrieval, database
configuration, and frontend asset delivery.

## Implementation notes

- Pydantic schemas validate input; API routes and MongoDB access are kept in
  separate modules.
- Timestamps are timezone-aware and normalized to UTC.
- The history API sorts records oldest-first, so the latest entries appear at
  the bottom of the table.
- The chart is rendered as native SVG without a chart-library dependency.
- The frontend uses text nodes for symptom descriptions rather than inserting
  user-provided text as HTML.
- The interface uses custom CSS with a shadcn-inspired visual style; it does
  not use React or the shadcn/ui package.
- Patient IDs identify the demo's records but do not provide access control.

## AI usage

**Tools:** GitHub Copilot; Claude.



**Verification:** I ran the automated tests (28 passed), checked JavaScript
syntax, and browser-tested the form, history, chart, and sidebar using mock API
responses.
