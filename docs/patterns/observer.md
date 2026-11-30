
# Phase 11 - Observer Pattern

## Problem

A low moisture reading should create an alert, a failed command should create a
different alert, and a WebSocket client should see both. Putting those reactions
inside `ReadingIngest` and `CommandService` would couple sensor and command code
to every consumer and make new reactions risky.

## Intent

Publish facts as domain events and let subscribers react independently. The
publisher does not know which alert rules, persistence, or realtime delivery are
attached.

## What is the Observer Pattern?

The Observer Pattern allows different parts of an application to react when something happens.

Instead of one class directly calling many other classes, it publishes an event. Other classes can subscribe to that event and handle it.

In my greenhouse application, I used this pattern to create alerts when sensor readings are too low, commands fail, or actuators enter an error state.

## Why I used it

My greenhouse already has sensors, actuators, commands and state changes.

I wanted to create alerts without putting all the alert logic inside those existing services.

The Observer Pattern helps me keep these responsibilities separate.

For example, ReadingIngest only needs to publish a ReadingCreated event. It does not need to know how alerts are stored.

## Where the pattern is used

The main files are:

- `backend/src/domain/events/events.py`

  Contains the different domain event classes.

- `backend/src/domain/events/bus.py`

  Contains EventBus and its subscribe and publish methods.

- `backend/src/application/alerts/subscribers.py`

  Contains MoistureThresholdSubscriber and AlertPersistenceSubscriber.

- `backend/src/application/alerts/wiring.py`

  Connects the subscribers to the EventBus.

- `backend/src/application/readings/service.py`

  Publishes ReadingCreated after saving tracked sensor readings.

- `backend/src/application/commands/service.py`

  Publishes CommandFailed when an accepted command fails.

- `backend/src/application/actuators/service.py`

  Publishes ActuatorStateChanged after a successful state transition.

- `backend/src/infrastructure/persistence/alert_repository.py`

  Saves and retrieves alerts from PostgreSQL.

- `backend/src/interfaces/api/alerts.py`

  Provides GET and PATCH /api/alerts for the feed and the Resolve action.

- `backend/src/application/realtime/ws_subscriber.py`

  Subscribes to the same event bus and serializes events for WebSocket clients.

- `frontend/src/components/alerts/EventFeed.tsx`

  Displays alerts in the dashboard.

- `frontend/src/services/realtime.ts`

  Opens the WebSocket and forwards typed events to the dashboard.

## Main participants

The publishers are ReadingIngest, CommandService and ActuatorStateService.

EventBus delivers events to registered subscribers.

MoistureThresholdSubscriber checks moisture readings against the assigned zone's minimum.

AlertPersistenceSubscriber saves important events as alerts in PostgreSQL.

The publishers do not directly call AlertRepository.

## Events implemented

### ReadingCreated

Published after a sensor reading is saved, but only when tracking_enabled is true.

It contains the device ID, location ID, zone ID, value, unit, source and recorded time.

Manual sensor reads, the background sampler and translated MQTT readings all use ReadingIngest.

### ThresholdCrossed

Published when a moisture reading is strictly below the assigned zone's minimum threshold.

The subscriber only checks readings with unit vwc and an assigned zone.

For example, if Tomato Zone has a low threshold of 0.30 and a reading is 0.10, an alert is created.

A reading equal to 0.30 does not trigger this event.

### CommandFailed

Published when an accepted actuator command fails during execution.

For example, the maximum run-time decorator may block a pump command with Max run time exceeded.

Rejected commands do not create this event.

### ActuatorStateChanged

Published after a successful actuator state transition.

Only a transition that enters the error state creates a critical alert.

Normal state changes do not create critical alerts.

## How the EventBus works

EventBus provides two methods:

- subscribe(event_type, handler)
- publish(event)

A subscriber registers a handler for an event class.

When the event is published, EventBus calls the registered handlers in subscription order.

The bus works inside the backend process.

Phase 12 adds a WebSocket subscriber to the same bus, so the browser receives
the events without a second event system.

## Alerts database

Alerts are saved in the alerts table.

Each alert contains:

- id
- location_id
- zone_id
- device_id
- severity
- message
- event_type
- status
- created_at
- acknowledged_at

The location, zone and device foreign keys are nullable and use ON DELETE SET NULL.

This means an alert can still exist without an assigned zone or location.

For example, the unassigned Simulation Water Pump created a command.failed alert with both location_id and zone_id set to null.

## Alert types

### Low moisture

Event type: threshold.crossed

Severity: warning

Message: Moisture below zone low

### Failed command

Event type: command.failed

Severity: warning

Message: The actual failure reason, such as Max run time exceeded

### Actuator error

Event type: state.changed

Severity: critical

Message: Actuator entered error

## API

GET /api/alerts

The endpoint returns alerts ordered by creation time, newest first.

The default status is active and the default limit is 50.

Supported filters are:

- status: active, resolved or all
- since
- location_id
- zone_id
- limit from 1 to 200

The endpoint is also included in Scalar documentation.

## Frontend Event Feed

The dashboard has a Greenhouse Events section.

It loads saved alerts from GET /api/alerts and refreshes them from the
WebSocket feed; polling remains the fallback while the socket is down.

Users can filter the feed by status and sort it by newest or severity.

The feed displays alert severity, message, event type and timestamp.

Because alerts are stored in PostgreSQL, they remain available after refreshing the dashboard.

## Realtime delivery (Phase 12)

The WebSocket endpoint is another Observer subscriber on the same EventBus.

`backend/src/interfaces/api/ws.py` accepts the connection and
`backend/src/application/realtime/ws_subscriber.py` broadcasts the serialized
envelope to connected browsers.

The frontend `frontend/src/services/realtime.ts` derives the socket URL from
`VITE_API_BASE_URL`, reconnects with backoff, and the event feed falls back to
polling while the socket is down.

## Testing

I manually tested all three required alerts.

The low-moisture test created a threshold.crossed warning for Tomato Zone.

The failed-command test created a command.failed warning with Max run time exceeded.

The state-transition test created a critical state.changed alert when a simulated actuator entered error.

I also created automated Observer Pattern tests.

The tests check event delivery order, alert persistence, tracking enabled and disabled, threshold comparisons, zone filtering, command failures, error transitions, rejected commands and API validation.

All 12 Observer integration test cases passed.

The six Phase 10 Command Pattern regression tests also passed after adding the Observer integration.

## Conclusion

The Observer Pattern makes the greenhouse easier to extend.

Sensors, commands and state changes can publish events without knowing which subscribers will react.

The subscribers handle moisture checks and alert storage separately.

This also prepares the application for adding realtime dashboard updates in Phase 12.

## Try this extension

Add a `DeviceOffline` event and a subscriber that creates a critical alert.

1. Define `DeviceOffline` in `backend/src/domain/events/events.py`.
2. Publish it from the sampler when a tracked sensor has missed several
   intervals.
3. Register a subscriber in `backend/src/application/alerts/wiring.py` that
   saves an alert through `AlertRepository`.
4. Add the event type to the WebSocket serializer and the frontend event
   union.
5. Test the subscriber in `backend/tests/test_observer_integration.py`.

`ReadingIngest` and `CommandService` do not change, because the new behavior is
another subscriber rather than another branch in the publishers.
