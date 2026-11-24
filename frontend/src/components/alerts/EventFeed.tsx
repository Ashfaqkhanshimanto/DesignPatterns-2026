
import { useEffect, useState } from "react";

import {
  fetchAlerts,
  fetchLocations,
  fetchLocationConfig,
  type AlertDto,
  type LocationDto,
  type ZoneDto,
} from "../../services/api";

export default function EventFeed() {
  const [alerts, setAlerts] = useState<AlertDto[]>([]);
  const [locations, setLocations] = useState<LocationDto[]>([]);
  const [zones, setZones] = useState<ZoneDto[]>([]);

  const [locationId, setLocationId] = useState("");
  const [zoneId, setZoneId] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Load greenhouse locations once.
  useEffect(() => {
    let active = true;

    fetchLocations()
      .then((data) => {
        if (active) setLocations(data);
      })
      .catch(() => {
        if (active) setError("Failed to load locations");
      });

    return () => {
      active = false;
    };
  }, []);

  // Load zones when the selected location changes.
  useEffect(() => {
    let active = true;

    setZoneId("");
    setZones([]);

    if (!locationId) {
      return;
    }

    fetchLocationConfig(locationId)
      .then((config) => {
        if (active) setZones(config.zones);
      })
      .catch(() => {
        if (active) setError("Failed to load zones");
      });

    return () => {
      active = false;
    };
  }, [locationId]);

  // Poll the alerts API every five seconds.
  useEffect(() => {
    let active = true;

    async function loadAlerts() {
      try {
        const data = await fetchAlerts({
          status: "active",
          locationId: locationId || undefined,
          zoneId: zoneId || undefined,
          limit: 50,
        });

        if (active) {
          setAlerts(data);
          setError("");
        }
      } catch {
        if (active) {
          setError("Failed to load greenhouse alerts");
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    setLoading(true);
    void loadAlerts();

    const interval = window.setInterval(() => {
      void loadAlerts();
    }, 5000);

    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, [locationId, zoneId]);

  function severityStyle(severity: AlertDto["severity"]) {
    if (severity === "critical") {
      return "bg-red-100 text-red-800";
    }

    if (severity === "warning") {
      return "bg-amber-100 text-amber-800";
    }

    return "bg-blue-100 text-blue-800";
  }

  return (
    <div className="space-y-5">
      <div>
        <h3 className="text-xl font-semibold text-slate-900">
          Greenhouse Events
        </h3>

        <p className="mt-1 text-sm text-slate-500">
          Active alerts refresh automatically every 5 seconds.
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <label className="space-y-1 text-sm">
          <span className="font-medium text-slate-700">
            Location
          </span>

          <select
            value={locationId}
            onChange={(event) => {
              setLocationId(event.target.value);
            }}
            className="w-full rounded-lg border border-slate-300 bg-white p-2"
          >
            <option value="">All locations</option>

            {locations.map((location) => (
              <option key={location.id} value={location.id}>
                {location.name}
              </option>
            ))}
          </select>
        </label>

        <label className="space-y-1 text-sm">
          <span className="font-medium text-slate-700">
            Zone
          </span>

          <select
            value={zoneId}
            onChange={(event) => {
              setZoneId(event.target.value);
            }}
            disabled={!locationId}
            className="w-full rounded-lg border border-slate-300 bg-white p-2 disabled:bg-slate-100"
          >
            <option value="">All zones</option>

            {zones.map((zone) => (
              <option key={zone.id} value={zone.id}>
                {zone.name}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error && (
        <p role="alert" className="text-sm text-red-600">
          {error}
        </p>
      )}

      {loading ? (
        <p className="text-sm text-slate-500">
          Loading events...
        </p>
      ) : alerts.length === 0 ? (
        <p className="rounded-lg bg-slate-50 p-4 text-sm text-slate-500">
          No active alerts found for the selected filters.
        </p>
      ) : (
        <div className="space-y-3">
          {alerts.map((alert) => (
            <div
              key={alert.id}
              className="rounded-lg border border-slate-200 p-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${severityStyle(
                    alert.severity,
                  )}`}
                >
                  {alert.severity.toUpperCase()}
                </span>

                <time className="text-xs text-slate-500">
                  {new Date(alert.created_at).toLocaleString()}
                </time>
              </div>

              <p className="mt-3 font-medium text-slate-900">
                {alert.message}
              </p>

              <p className="mt-1 text-xs text-slate-500">
                {alert.event_type}
              </p>

              {alert.device_id && (
                <p className="mt-2 break-all text-xs text-slate-500">
                  Device: {alert.device_id}
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
