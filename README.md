# Smart Greenhouse

A full-stack smart greenhouse control system built for the Design Patterns 2026 course.

## Technology Stack

### Backend
- Python 3.11+
- FastAPI
- SQLAlchemy
- Alembic
- PostgreSQL
- Scalar API documentation

### Frontend
- React
- TypeScript
- Vite
- Tailwind CSS v4
- React Router

### Database
- PostgreSQL 16
- Docker Compose

## Prerequisites

Install the following before starting:

- Python 3.11 or newer
- Node.js 20 or newer
- Docker Desktop
- Git

You can check them with:

```powershell
python --version
node --version
docker --version
docker compose version
git --version
```

## First-time Setup

### 1. Clone the repository

```powershell
git clone https://github.com/Ashfaqkhanshimanto/DesignPatterns-2026.git
cd DesignPatterns-2026
```

### 2. Create the local environment file

```powershell
copy .env.example .env
```

The `.env` file is for local development and must not be committed to Git.

### 3. Start PostgreSQL

Make sure Docker Desktop is running.

```powershell
docker compose up -d
```

Check that PostgreSQL is healthy:

```powershell
docker compose ps
```

### 4. Set up the backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

### 5. Apply database migrations

Still inside the `backend` folder:

```powershell
alembic upgrade head
```

Check the current migration:

```powershell
alembic current
```

### 6. Set up the frontend

Return to the repository root and enter the frontend folder:

```powershell
cd ..
cd frontend
npm install
```

## Daily Start

The application uses three parts:

1. PostgreSQL
2. FastAPI backend
3. React frontend

### Start PostgreSQL

From the repository root:

```powershell
docker compose up -d
```

### Start the backend

Open another PowerShell window:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn main:app --app-dir src --reload
```

### Start the frontend

Open another PowerShell window:

```powershell
cd frontend
npm run dev
```

## Application URLs

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Dashboard | http://localhost:5173/dashboard |
| API | http://localhost:8000 |
| Health API | http://localhost:8000/health |
| Scalar API documentation | http://localhost:8000/scalar |
| OpenAPI JSON | http://localhost:8000/openapi.json |
| WebSocket | ws://localhost:8000/api/ws |

FastAPI Swagger documentation at `/docs` is disabled because this project uses Scalar.

## Dashboard

The dashboard at `/dashboard` is organized around monitoring and control:

- A summary strip shows locations, sensors, actuators, and active alerts; the alert tile updates from the WebSocket feed.
- A sticky section bar jumps to Sensors, Devices, Configuration, Automation, Overview, History, Controls, and Events, and highlights the section in view.
- Most panels use loading skeletons, explicit empty copy, and retryable error states; a route error boundary catches render failures and unknown routes show a 404 page.
- The header shows the REST health check and the WebSocket status (`Live`, `Connecting`, `Live down`); the socket reconnects with exponential backoff capped at 15 seconds.
- History charts persisted `sensor_readings` for a moisture sensor over 1 hour, 24 hours, or 7 days.

### Phase 13 checklist

| Area | Result |
|---|---|
| Overview | Single refresh plus an "Updated ... ago" indicator that flips to Stale after 60 seconds. |
| Sensors | Latest value and sparkline per card; responsive two-column cards from `md` upward. |
| Automation | Saved strategy loaded from persisted config. |
| Controls | Pump start asks for confirmation; loading and error states added. |
| Events | Active/all filter, severity/newest sort, scrollable feed, and persistent resolve. |
| Config | Editing an existing location is deferred (create/delete remains). |

### Historical readings API

`GET /api/sensors/{device_id}/readings?from=<iso>&to=<iso>&limit=500` returns readings oldest-to-newest. `from` and `to` are optional ISO-8601 timestamps. The existing `ix_sensor_readings_device_recorded_at` index covers the range query, so Phase 13 adds no migration. The chart queries this endpoint instead of generating client-side values.

Alerts can be resolved with `PATCH /api/alerts/{alert_id}` and `{ "status": "resolved" }`; resolved alerts remain visible with `GET /api/alerts?status=all`.

## Tests, Docs, and Demo (Phase 14)

Phase 14 closes the optional enrichment track with pattern-seam tests, HTTP + PostgreSQL integration tests, an empty-database migration check, an API-only demo script, and a written walkthrough.

### Phase 14 checklist

| Area | Result |
|---|---|
| Pattern-seam tests | Factory Method, Abstract Factory, Builder, Adapter, Strategy, Facade, State, Decorator, Command, and Observer covered under `backend/tests/` (unit where practical, HTTP + DB for command execution). |
| Integration tests | `backend/tests/test_phase14_api.py` exercises location config, sensor read, strategy swap, and pump command against PostgreSQL inside a rollback transaction. |
| Migration smoke | `backend/scripts/migration_smoke.py` creates an empty database, runs `alembic upgrade head`, prints the revision, and drops it. |
| API scenario | `backend/scripts/demo_scenario.py` runs health, automation, start/stop pump, command history, and alert checks. |
| Demo narrative | [`docs/demo.md`](docs/demo.md) tells one story with UI areas and module paths. |
| Pattern notes | Ten `docs/patterns/*.md` files, each with a problem, intent, code pointers, and a "Try this extension" exercise. |
| Frontend component tests | Not added. Phase 14 asks for one of component tests, browser E2E, or an API-only scenario; the API-only script was chosen, and the UI flows were verified manually in Phase 13. |

### Run the backend tests

From `backend`:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Every integration test runs inside a transaction that is rolled back afterwards. To keep the suite isolated from development data, create a separate database and point `DATABASE_URL` at it:

```powershell
# From the repository root
docker compose exec postgres createdb -U greenhouse greenhouse_test

cd backend
$env:DATABASE_URL = "postgresql+psycopg://greenhouse:greenhouse@127.0.0.1:5434/greenhouse_test"
.\\.venv\\Scripts\\python.exe -m alembic upgrade head
.\\.venv\\Scripts\\python.exe -m pytest -q
```

With `DATABASE_URL` pointed at the test database, the suite never touches development data, and each test's rows are rolled back. Drop the test database when finished:

```powershell
docker compose exec postgres dropdb -U greenhouse greenhouse_test
```

### Migration smoke test

From `backend`, with the virtual environment available:

```powershell
.\\.venv\\Scripts\\python.exe scripts\\migration_smoke.py
```

Expected output ends with the current revision and a dropped temporary database:

```text
alembic upgrade head: OK
Revision: b81e4c7a9d20
Dropped database: greenhouse_migration_smoke_...
```

### Demo scenario and narrative

With PostgreSQL, the backend, and the frontend running, seed the demo data and then run:

```powershell
cd backend
$env:PYTHONPATH = "src"
.\\.venv\\Scripts\\python.exe -m infrastructure.seed
.\\.venv\\Scripts\\python.exe scripts\\demo_scenario.py
```

The script prints the HTTP status of each step and leaves the demo pump idle. Use `API_BASE_URL` to target another host. The full click path, expected results, and module pointers are in [`docs/demo.md`](docs/demo.md).

### Pattern notes

| Phase | Pattern | Note |
|---|---|---|
| 2 | Factory Method | [`docs/patterns/factory-method.md`](docs/patterns/factory-method.md) |
| 3 | Abstract Factory | [`docs/patterns/abstract-factory.md`](docs/patterns/abstract-factory.md) |
| 4 | Builder | [`docs/patterns/builder.md`](docs/patterns/builder.md) |
| 5 | Adapter | [`docs/patterns/adapter.md`](docs/patterns/adapter.md) |
| 6 | Strategy | [`docs/patterns/strategy.md`](docs/patterns/strategy.md) |
| 7 | Facade | [`docs/patterns/facade.md`](docs/patterns/facade.md) |
| 8 | State | [`docs/patterns/state.md`](docs/patterns/state.md) |
| 9 | Decorator | [`docs/patterns/decorator.md`](docs/patterns/decorator.md) |
| 10 | Command | [`docs/patterns/command.md`](docs/patterns/command.md) |
| 11 | Observer | [`docs/patterns/observer.md`](docs/patterns/observer.md) |

## Realtime (WebSocket)

All REST resources live under `/api/...`. The health check stays at `/health`, and Scalar stays at `/scalar`.

The dashboard receives live updates from `WS /api/ws`:

```text
ws://localhost:8000/api/ws
```

Use `wss://` when the API is served over HTTPS. The frontend derives this URL from `VITE_API_BASE_URL`.

Every message uses one envelope:

```json
{ "type": "reading.created", "payload": { "device_id": "...", "value": 0.45 } }
```

Message types:

| Type | Payload |
|---|---|
| `reading.created` | `device_id`, `location_id`, `zone_id`, `value`, `unit`, `source`, `recorded_at` |
| `actuator.state_changed` | `device_id`, `location_id`, `zone_id`, `state` |
| `alert.created` | `id`, `location_id`, `zone_id`, `device_id`, `severity`, `message`, `event_type`, `status`, `created_at` |

The WebSocket is another Observer subscriber on the same `EventBus` used in Phase 11. It only serializes events; alert rules and persistence stay in `AlertPersistenceSubscriber`. The header badge shows `Live`, `Connecting`, or `Live down`, and the event feed falls back to polling when the socket is down.

### WebSocket smoke test

1. Start PostgreSQL, the backend, and the frontend.
2. Open the dashboard and check the header shows `Live`.
3. Open the browser console on the dashboard and run:

```javascript
const ws = new WebSocket("ws://localhost:8000/api/ws");
ws.onmessage = (event) => console.log(event.data);
```

4. In another tab or with Scalar, call `POST /api/sensors/{id}/read` for a tracked moisture sensor whose value is below its zone threshold, or `POST /api/commands` with a command that fails. The console receives `reading.created` and/or `alert.created` without a page refresh.

## Database

PostgreSQL 16 runs through Docker Compose on host port `5434` (`5432` inside the container).

The backend connects to the database using the `DATABASE_URL` value from `.env`. The example value is:

```text
postgresql+psycopg://greenhouse:greenhouse@127.0.0.1:5434/greenhouse
```

### Migrations

Run migrations from the `backend` folder:

```powershell
alembic upgrade head
```

A fresh database is built by the full migration chain, ending at `b81e4c7a9d20` (Phase 12 schema hardening). The Phase 12 revision is forward-only and adds composite indexes for the live alert feed:

| Index | Columns | Supports |
|---|---|---|
| `ix_alerts_status_created_at` | `(status, created_at)` | default active alert feed |
| `ix_alerts_location_created_at` | `(location_id, created_at)` | location-filtered feed |
| `ix_alerts_zone_created_at` | `(zone_id, created_at)` | zone-filtered feed |

Foreign keys keep the `ON DELETE` policies added in earlier phases:

| Relationship | ON DELETE |
|---|---|
| `zones.location_id` → `locations` | `CASCADE` |
| `automation_rules.location_id` → `locations` | `CASCADE` |
| `devices.location_id` → `locations` | `SET NULL` |
| `devices.zone_id` → `zones` | `SET NULL` |
| `sensor_readings.device_id` → `devices` | `CASCADE` |
| `actuator_states.device_id` → `devices` | `CASCADE` |
| `actuator_execution_log.device_id` → `devices` | `CASCADE` |
| `command_log.device_id` → `devices` | `CASCADE` |
| `alerts.device_id` → `devices` | `SET NULL` |
| `alerts.location_id` → `locations` | `SET NULL` |
| `alerts.zone_id` → `zones` | `SET NULL` |

The realtime fan-out is in-process, which matches the course's single-backend-worker setup. Running multiple API workers would need an external broker to share events between processes.

### Demo seed

The seed is idempotent and can be rerun safely. It creates one demo location, one zone, a moisture sensor, a water pump, and one reading.

Local venv (from `backend`):

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m infrastructure.seed
```

Docker Compose (from the repository root):

```powershell
docker compose exec backend python -m infrastructure.seed
```

## Project Structure

```text
DesignPatterns-2026/
├── backend/
│   ├── alembic/
│   ├── scripts/
│   │   ├── demo_scenario.py
│   │   └── migration_smoke.py
│   ├── tests/
│   └── src/
│       ├── domain/
│       ├── application/
│       ├── infrastructure/
│       └── interfaces/
├── frontend/
│   └── src/
├── docs/
│   ├── demo.md
│   ├── patterns/
│   └── phases/
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

## Course Phases

The Smart Greenhouse project is developed gradually throughout the course.

See the phase order here:

[Course phase order](docs/phases/README.md)