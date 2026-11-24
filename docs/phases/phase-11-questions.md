# Phase 11 — Observer questions

**Pattern / focus:** Observer.

**Read first:** [Guide 11](../../materials/guides/11-observer.md) · [Requirements](requirements.md)

## How to answer

- Use your own wording. Do not paste teaching-example types (for example live auction bids) as if they were your greenhouse classes.
- When a question asks about _this application_, refer to the event bus, alerts, publishers, and the event feed from the lab.
- Short answers are fine when the question is narrow. Write a few sentences when it asks you to explain or compare.
- Write each answer inside the matching **Your Answer** note. Replace the placeholder; leave the question text unchanged.

## A. Pattern

1. State the intent of Observer in plain language. What is a **one-to-many** dependency here, and why must the subject notify dependents **without** knowing their concrete classes?

> [!NOTE]
> **_Your Answer_**
>
> Observer lets one part of the program tell other parts when something happens. One-to-many means one event can reach several subscribers. In my greenhouse, ReadingIngest publishes a reading event, and the event bus sends it to whoever subscribed. The publisher doesn't need to know the subscriber classes. This way I can add another listener later without rewriting the reading code.

2. Name the participants (**subject / event bus**, **observer / subscriber**, **concrete observers**, **event**, **publisher**). What does `subscribe` / `unsubscribe` / `publish` (or `notify`) each do? This example’s `EventBus` implements `subscribe` and `publish` only.

> [!NOTE]
> **_Your Answer_**
>
> The subject is my EventBus. The observers are its subscribed handlers, and the concrete observers are MoistureThresholdSubscriber and AlertPersistenceSubscriber. ReadingCreated and CommandFailed are examples of event objects. ReadingIngest and CommandService are publishers. `subscribe` registers a handler, and `publish` sends an event to the registered handlers. `unsubscribe` would remove a handler, but our Phase 11 EventBus does not implement it.

3. When should you use Observer, and when should you skip it (only one listener forever; or you need a strict multi-step workflow with guaranteed order)?

> [!NOTE]
> **_Your Answer_**
>
> I would use Observer when several parts of the greenhouse may need to react to the same event, like saving alerts and later updating the dashboard. I would skip it for a simple direct call with just one fixed listener. I also wouldn't use it by itself for a strict workflow where every step must finish successfully in order, because that needs more control over errors and execution.

## B. This phase of the application

4. Give at least two **domain events** you publish in this lab, including `reading.created` (only when `tracking_enabled` is true), a threshold-crossed event, command-failed, and `ActuatorStateChanged`. The persistence subscriber stores `state.changed` only when that state is `error`. Who publishes `reading.created`, and why do a manual read, the simulation sampler, and MQTT translation share that one ingest publish? Why must a publisher **not** import the alerts repository or the UI?

> [!NOTE]
> **_Your Answer_**
>
> My events include ReadingCreated (`reading.created`), ThresholdCrossed (`threshold.crossed`), CommandFailed (`command.failed`), and ActuatorStateChanged (`state.changed`). ReadingIngest publishes ReadingCreated after saving a reading, only if tracking is enabled. The moisture subscriber publishes ThresholdCrossed if the value is below the zone's low limit. CommandService publishes a failure event, and ActuatorStateService publishes after a legal state change. The alert subscriber only saves `state.changed` when the new state is `error`. Manual reads, the sampler, and translated MQTT readings all use ReadingIngest so they follow one rule. The publishers should not import AlertRepository or the UI because their job is to report events, not decide who handles them.

5. What does `AlertPersistenceSubscriber` (or your equivalent) do when it handles an event? Name the three stored rows: `threshold.crossed` / `warning` / `Moisture below zone low`, `command.failed` / `warning` / the failure message, and `state.changed` / `critical` / `Actuator entered error`. Why do alerts live in the `alerts` table so the event feed still shows them after a **refresh**?

> [!NOTE]
> **_Your Answer_**
>
> AlertPersistenceSubscriber receives events and uses AlertRepository to save the alerts. For low moisture it saves `threshold.crossed`, `warning`, and `Moisture below zone low`. For a failed command it saves `command.failed`, `warning`, and the actual failure message, such as `Max run time exceeded`. When an actuator enters error, it saves `state.changed`, `critical`, and `Actuator entered error`. These are stored in PostgreSQL's `alerts` table, not only in React memory. That is why the event feed still shows them after I refresh the page.

6. The dashboard Event feed **polls** `GET /api/alerts` every 5 seconds in this phase. `services/realtime.ts` is only a **stub**. Why is full WebSocket **not** required in this phase? What should Phase 12 plug into so you do **not** re-implement pub/sub inside socket handlers? Phase 12 subscribes a dashboard socket to this same bus, and the example publishes `AlertCreated` after each insert for that socket.

> [!NOTE]
> **_Your Answer_**
>
> Phase 11 is about making the event bus, subscribers, saved alerts, and polling feed work. My EventFeed calls `GET /api/alerts` every five seconds, which is enough for this phase. `realtime.ts` is just a placeholder, so I didn't add WebSockets yet. In Phase 12, the WebSocket should subscribe to the existing EventBus instead of building a separate notification system. An AlertCreated event after saving an alert could then tell the socket to update the dashboard.

7. Describe the must-demo path: a **tracked** low-moisture reading leads to an alert row that appears in the feed after poll. Which objects collaborate (reading pipeline → bus → subscriber → API → UI), and which object must **not** write the alert directly? What is stored, and what is not published, when `tracking_enabled` is false?

> [!NOTE]
> **_Your Answer_**
>
> I tested a tracked soil sensor in Tomato Zone. ReadingIngest saved a `0.10` VWC reading, the EventBus delivered ReadingCreated, and MoistureThresholdSubscriber saw that it was below the zone's `0.30` low threshold. It published ThresholdCrossed, then AlertPersistenceSubscriber saved the warning. `GET /api/alerts` returned it, and EventFeed showed it when polling. ReadingIngest must not save the alert directly. If tracking is false, the reading is still saved in the readings table, but ReadingCreated is not published, so that reading does not trigger a threshold alert.

## C. Compare, contrast, and scenarios

8. Contrast Observer with **Facade**. Facade simplifies **calling into** a subsystem. Observer **fans out** notifications after something happened. How do both appear in this greenhouse (Phase 7 overview vs this phase)?

> [!NOTE]
> **_Your Answer_**
>
> Facade and Observer solve different problems. In Phase 7, my overview facade collects greenhouse information so the dashboard can get it through one simpler interface. That makes calling into several parts of the system easier. In Phase 11, Observer works the other way: after something happens, like a low moisture reading, the EventBus notifies subscribers. So Facade simplifies requests, while Observer spreads event notifications.

9. Contrast Observer with **Command**. Command captures **intent to act**. Observer propagates **outcomes**. How can `execute()` publish an event without the command class knowing who persists alerts?

> [!NOTE]
> **_Your Answer_**
>
> In Phase 10, a command object represents an action I want to perform, such as `stop_pump`. The invoker executes it through the actuator port. Observer is about informing other parts of the application about what happened afterward. In my implementation, CommandService catches an execution failure and publishes CommandFailed on the EventBus. The command class does not need to know about AlertPersistenceSubscriber or PostgreSQL alerts, because the bus delivers the event for it.

10. One subscriber throws during `notify` / `publish` and aborts the loop, so later subscribers never run. Why is that a trap? What should the bus do so a failing alert writer does not block metrics (or later WebSocket) subscribers?

> [!NOTE]
> **_Your Answer_**
>
> This is a problem because one broken subscriber could stop other subscribers from receiving an important event. For example, if saving an alert fails, a future metrics listener or WebSocket listener might never get notified. Our current EventBus calls handlers directly, so an exception can stop the loop. A safer version should catch and record failures for each handler, continue notifying the other subscribers, and have a clear way to report or retry the failed work. That improvement would need proper tests too.
