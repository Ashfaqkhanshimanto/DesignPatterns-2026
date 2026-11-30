"""API-only Phase 14 demo scenario.

Start the backend, then run from ``backend``:

    python scripts/demo_scenario.py

The script prints every request's HTTP status and leaves the demo pump idle.
It expects the demo seed to have created "Demo Greenhouse" and
"Demo Water Pump" (see the README).
"""

from __future__ import annotations

import os
import sys

import httpx

BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")
TIMEOUT = 10.0


class Demo:
    def __init__(self, client: httpx.Client) -> None:
        self.client = client
        self.failures: list[str] = []

    def report(self, title: str, response: httpx.Response, expected: int = 200):
        ok = response.status_code == expected

        print(
            f"[{'ok' if ok else 'FAIL'}] {title} "
            f"-> HTTP {response.status_code}"
        )

        if not ok:
            print(f"       {response.text[:300]}")
            self.failures.append(title)

        return response

    def get(self, path: str, **kwargs) -> httpx.Response:
        return self.client.get(path, **kwargs)

    def post(self, path: str, **kwargs) -> httpx.Response:
        return self.client.post(path, **kwargs)

    def put(self, path: str, **kwargs) -> httpx.Response:
        return self.client.put(path, **kwargs)


def find_location(client: httpx.Client, demo: Demo) -> dict:
    response = demo.report(
        "GET /api/locations",
        client.get("/api/locations"),
    )
    response.raise_for_status()

    locations = response.json()

    for location in locations:
        if location["name"] == "Demo Greenhouse":
            return location

    if locations:
        return locations[0]

    created = demo.report(
        "POST /api/locations/config (no location existed)",
        client.post(
            "/api/locations/config",
            json={
                "location_name": "Demo Greenhouse",
                "zones": [
                    {
                        "name": "Tomato Zone",
                        "moisture_threshold_low": 0.30,
                        "moisture_threshold_high": 0.70,
                        "schedule": {},
                    }
                ],
            },
        ),
        expected=201,
    )
    created.raise_for_status()

    return created.json()["location"]


def find_pump(client: httpx.Client, demo: Demo) -> dict | None:
    response = demo.report(
        "GET /api/devices?role=actuator",
        client.get("/api/devices", params={"role": "actuator"}),
    )
    response.raise_for_status()

    pumps = [
        device
        for device in response.json()
        if device["device_type"] == "water_pump"
    ]

    for pump in pumps:
        if pump["display_name"] == "Demo Water Pump":
            return pump

    return pumps[0] if pumps else None


def main() -> int:
    with httpx.Client(base_url=BASE_URL, timeout=TIMEOUT) as client:
        demo = Demo(client)

        print(f"Phase 14 demo scenario against {BASE_URL}")

        health = demo.report(
            "GET /health",
            client.get("/health"),
        )
        health.raise_for_status()

        if health.json() != {"status": "ok", "db": "ok"}:
            print("       health response was not ok/db ok")
            demo.failures.append("health")

        location = find_location(client, demo)
        location_id = location["id"]

        print(f"\nLocation: {location['name']} ({location_id})")

        saved = demo.report(
            "PUT automation strategy (aggressive)",
            client.put(
                f"/api/locations/{location_id}/automation/strategy",
                json={"strategy_key": "aggressive"},
            ),
        )
        saved.raise_for_status()

        evaluation = demo.report(
            "POST automation evaluate",
            client.post(
                f"/api/locations/{location_id}/automation/evaluate"
            ),
        )
        evaluation.raise_for_status()

        recommendation = evaluation.json()

        print(
            "       Recommendation: "
            f"{recommendation['action']} - {recommendation['reason']}"
        )

        pump = find_pump(client, demo)

        if pump is None:
            print(
                "\nNo water pump found. Run the demo seed first:\n"
                "  python -m infrastructure.seed"
            )
            return 1

        pump_id = pump["id"]

        print(
            f"\nPump: {pump['display_name']} "
            f"({pump_id}), state={pump['state']}"
        )

        # Make the scenario repeatable: a pump left running is stopped first.
        if pump["state"] == "running":
            demo.report(
                "POST /api/commands (stop_pump, reset before demo)",
                client.post(
                    "/api/commands",
                    json={
                        "command_type": "stop_pump",
                        "device_id": pump_id,
                    },
                ),
            )

        start = demo.report(
            "POST /api/commands (start_pump)",
            client.post(
                "/api/commands",
                json={
                    "command_type": "start_pump",
                    "device_id": pump_id,
                    "payload": {},
                },
            ),
        )
        start.raise_for_status()

        command_id = start.json()["id"]

        state = demo.report(
            "GET actuator state",
            client.get(f"/api/devices/{pump_id}/state"),
        )
        state.raise_for_status()

        if state.json()["state"] != "running":
            print(
                "       expected running, got "
                f"{state.json()['state']}"
            )
            demo.failures.append("pump state after start")

        history = demo.report(
            "GET /api/commands?limit=5",
            client.get("/api/commands", params={"limit": 5}),
        )
        history.raise_for_status()

        if command_id not in [row["id"] for row in history.json()]:
            print("       newest command was not in history")
            demo.failures.append("command history")

        stop = demo.report(
            "POST /api/commands (stop_pump, restore idle)",
            client.post(
                "/api/commands",
                json={
                    "command_type": "stop_pump",
                    "device_id": pump_id,
                },
            ),
        )
        stop.raise_for_status()

        alerts = demo.report(
            "GET /api/alerts?limit=5",
            client.get("/api/alerts", params={"limit": 5}),
        )
        alerts.raise_for_status()

        print(f"\nActive alerts returned: {len(alerts.json())}")

        if demo.failures:
            print("\nFAILED steps:")
            for failure in demo.failures:
                print(f"  - {failure}")
            return 1

        print("\nAll Phase 14 scenario steps passed.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
