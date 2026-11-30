# Smart Greenhouse Demo Walkthrough

This is the Phase 14 story: one greenhouse session that touches the Factory,
Adapter, Observer, Strategy, Facade, Command, State, and Decorator patterns.
Every step names the dashboard area a reviewer should look at and the module
that implements the behavior.

The story uses the demo seed, so it can be repeated safely.

## Before the demo

From the repository root:

```powershell
docker compose up -d
```

Apply the migrations and seed the demo data:

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m infrastructure.seed
```

Start the backend and frontend in separate terminals:

```powershell
cd backend
.\\.venv\\Scripts\\Activate.ps1
uvicorn main:app --app-dir src --reload
```

```powershell
cd frontend
npm run dev
```

Open http://localhost:5173/dashboard. The header should show `Live` for the
WebSocket and `db ok` for the REST health check.

The demo seed creates one location (`Demo Greenhouse`), one zone
(`Tomato Zone`), one moisture sensor (`Demo Moisture Sensor`), one water pump
(`Demo Water Pump`), and one reading.

## The story

### 1. Read (Adapter) → event (Observer)

**UI:** the Sensors section. Find `Demo Moisture Sensor` and select **Read now**.

**What happens:** the API loads the device, selects the simulation adapter,
normalizes the result into a `Reading`, saves it, and publishes a
`ReadingCreated` event. The card shows the new value and sparkline; the Events
feed receives the persisted alert if the value is below the zone low threshold.

**Code:**

| Step | Module |
|---|---|
| HTTP endpoint | `backend/src/interfaces/api/sensors.py` (`POST /api/sensors/{id}/read`) |
| Adapter selection | `backend/src/application/readings/service.py` (`ReadingIngest`) |
| Sensor adapter | `backend/src/infrastructure/adapters/sensors/simulation.py` |
| Normalized reading | `backend/src/domain/sensors/reading.py` |
| Publish | `backend/src/domain/events/bus.py` |
| Alert subscriber | `backend/src/application/alerts/subscribers.py` |
| UI card | `frontend/src/features/sensors/SensorList.tsx` |

### 2. Strategy + Facade overview

**UI:** the Automation section. Choose `aggressive`, select **Save Strategy**,
then select **Evaluate**. The recommendation appears on the panel; refresh the
Overview panel to see the same recommendation computed through the facade.

**What happens:** the saved `strategy_key` is loaded from `automation_rules`.
The aggressive strategy compares the latest moisture reading with the midpoint
of the zone's low/high thresholds; the conservative strategy compares it with
the low threshold. Both receive the same `LocationAutomationContext`, but they
can return different actions. The Overview facade reuses the same automation
service instead of duplicating the decision.

**Code:**

| Step | Module |
|---|---|
| Strategy interface and implementations | `backend/src/domain/automation/strategy.py` |
| Context | `backend/src/domain/automation/context.py` |
| Application service | `backend/src/application/automation/service.py` |
| HTTP endpoints | `backend/src/interfaces/api/automation.py` |
| Facade | `backend/src/application/overview/facade.py` |
| UI panel | `frontend/src/features/automation/StrategyPanel.tsx` |
| Overview panel | `frontend/src/components/overview/OverviewPanel.tsx` |

For the seeded data, a moisture value around `0.45` is above the conservative
low threshold (`0.30`) but below the aggressive trigger (`0.50`). Switching
the saved strategy changes the recommendation from `wait` to `irrigate`.

### 3. Command + State + Decorator

**UI:** the Controls section. Select **Start Pump** on `Demo Water Pump` and
confirm the dialog. The state badge changes to `running`, the execution log
appends an entry, and the command history shows `success`.

**What happens:** the HTTP handler passes the request to `CommandService`.
`CommandInvoker` selects `StartPumpCommand`. The State rules allow
`idle → running`. Execution goes through the decorated actuator port:
`LoggingActuatorDecorator` wraps `MaxRuntimeActuatorDecorator`, which wraps the
simulation adapter. The state is saved in PostgreSQL and a command log row is
written.

**Code:**

| Step | Module |
|---|---|
| Command classes | `backend/src/domain/commands/pump.py` |
| Invoker and registry | `backend/src/domain/commands/invoker.py` |
| Application service | `backend/src/application/commands/service.py` |
| State transition rules | `backend/src/domain/actuators/state.py` |
| Decorator wiring | `backend/src/application/actuators/execution_service.py` |
| Decorators | `backend/src/infrastructure/adapters/actuators/logging_decorator.py`, `max_runtime_decorator.py` |
| HTTP endpoint | `backend/src/interfaces/api/commands.py` |
| UI panel | `frontend/src/components/commands/CommandPanel.tsx` |

Rejected commands are just as important as successful ones. Starting the pump
again while it is `running` returns HTTP 409 with `status: rejected`, does not
change the state, and writes a rejected row to `command_log`.

Finish this step with **Stop Pump** so the demo leaves the pump idle.

### 4. WebSocket feed (Phase 12)

**UI:** the header connection badge and the Events section.

**What happens:** the WebSocket subscriber is another Observer on the same
`EventBus`. It serializes `reading.created`, `actuator.state_changed`, and
`alert.created` messages. The dashboard updates without a refresh. The badge
shows `Live`; if the backend restarts, it shows `Live down` and reconnects with
exponential backoff capped at 15 seconds.

**Code:**

| Step | Module |
|---|---|
| WebSocket endpoint | `backend/src/interfaces/api/ws.py` |
| Subscriber | `backend/src/application/realtime/ws_subscriber.py` |
| Connection manager | `backend/src/application/realtime/connection_manager.py` |
| Frontend socket | `frontend/src/services/realtime.ts` |
| Badge | `frontend/src/components/ConnectionStatus.tsx` |
| Event feed | `frontend/src/components/alerts/EventFeed.tsx` |

### 5. Alerts and history (Phase 13 polish)

**UI:** the Events and History sections.

- Events has an active/all filter, newest/severity sort, and **Resolve**. The
  Resolve action calls `PATCH /api/alerts/{id}` and persists `status=resolved`.
- History charts persisted `sensor_readings` for a moisture sensor over 1 hour,
  24 hours, or 7 days. Changing the range re-queries
  `GET /api/sensors/{id}/readings?from=...&to=...`; the chart never invents
  client-side values.

**Code:**

| Step | Module |
|---|---|
| Alert filters and resolve | `backend/src/interfaces/api/alerts.py` |
| Reading range query | `backend/src/interfaces/api/sensors.py` |
| Range repository | `backend/src/infrastructure/persistence/reading_repository.py` |
| History chart | `frontend/src/features/sensors/MoistureChart.tsx` |
| SVG chart | `frontend/src/components/charts/ReadingChart.tsx` |
| Alert feed | `frontend/src/components/alerts/EventFeed.tsx` |

## API-only walkthrough

The same happy path is available without clicking, which is useful for a
recorded demo or a quick reviewer check. With the backend running:

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\demo_scenario.py
```

The script prints the HTTP status for each step:

1. `GET /health` → `ok` / `db ok`
2. `GET /api/locations` and `PUT .../automation/strategy` (aggressive)
3. `POST .../automation/evaluate` → recommendation
4. `POST /api/commands` (`start_pump`) → `success`
5. `GET /api/devices/{id}/state` → `running`
6. `GET /api/commands?limit=5` → the new command in history
7. `POST /api/commands` (`stop_pump`) → pump restored to `idle`
8. `GET /api/alerts?limit=5` → current active feed

Use `API_BASE_URL` to point at another host:

```powershell
$env:API_BASE_URL = "http://localhost:8000"
```

If the script reports that no pump exists, run the demo seed first.

## What the tests prove

| Seam | Test |
|---|---|
| Factory Method defaults | `backend/tests/test_sensor_creators.py` |
| Abstract Factory families | `backend/tests/test_device_family_factory.py` |
| Builder validation | `backend/tests/test_location_config_builder.py` |
| Adapter normalization | `backend/tests/test_sensor_adapters.py`, `test_reading_ingest.py` |
| Strategy swap | `backend/tests/test_automation_strategy.py`, `test_phase14_api.py` |
| Facade overview | `backend/tests/test_overview.py` |
| State transitions | `backend/tests/test_actuator_state.py` |
| Decorator policies | `backend/tests/test_actuator_decorators.py` |
| Command + state + log | `backend/tests/test_commands_integration.py`, `test_phase14_api.py` |
| Observer + alerts | `backend/tests/test_observer_integration.py` |
| HTTP + DB happy path | `backend/tests/test_phase14_api.py` |
| Realtime fan-out | `backend/tests/test_realtime.py` |

Unit tests need no database. The integration tests use the configured
PostgreSQL database inside a transaction that is rolled back after each test.

## Migration smoke test

The empty-database check creates a temporary database, runs the whole Alembic
chain, prints the revision, and drops the database:

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\migration_smoke.py
```

Expected output includes:

```text
alembic upgrade head: OK
Revision: b81e4c7a9d20
Dropped database: greenhouse_migration_smoke_...
```

The same check can be done by hand with an empty database:

```powershell
docker compose exec postgres createdb -U greenhouse greenhouse_smoke
$env:DATABASE_URL = "postgresql+psycopg://greenhouse:greenhouse@127.0.0.1:5434/greenhouse_smoke"
cd backend
alembic upgrade head
alembic current
```

## Reviewer checklist

- [ ] Health badge shows `db ok` and the socket badge shows `Live`.
- [ ] Reading a sensor updates the card and possibly the Events feed.
- [ ] Aggressive and conservative strategies give different recommendations for the same context.
- [ ] Starting the pump requires confirmation and shows `running`.
- [ ] Stopping the pump restores `idle`.
- [ ] The Events feed filters and resolves alerts.
- [ ] History changes when the time range or moisture sensor changes.
- [ ] `scripts/demo_scenario.py` exits 0.
- [ ] `scripts/migration_smoke.py` exits 0.
- [ ] Each pattern has a `docs/patterns/*.md` note with a "Try this extension" idea.

## Related documents

- [Phase index](phases/README.md)
- [Factory Method](patterns/factory-method.md), [Abstract Factory](patterns/abstract-factory.md), [Builder](patterns/builder.md), [Adapter](patterns/adapter.md)
- [Strategy](patterns/strategy.md), [Facade](patterns/facade.md), [State](patterns/state.md), [Decorator](patterns/decorator.md), [Command](patterns/command.md), [Observer](patterns/observer.md)
- [Main README](../README.md)
