import { useEffect, useState } from "react";

import {
  fetchAlerts,
  fetchLocations,
  fetchLocationConfig,
  resolveAlert,
  type AlertDto,
  type LocationDto,
  type ZoneDto,
} from "../../services/api";
import {
  subscribeRealtime,
  subscribeRealtimeStatus,
} from "../../services/realtime";
import { PanelSkeleton } from "../ui/Skeleton";

const severityOrder: Record<AlertDto["severity"], number> = {
  critical: 0,
  warning: 1,
  info: 2,
};

function severityStyle(severity: AlertDto["severity"]) {
  if (severity === "critical") {
    return "bg-error-soft text-error";
  }

  if (severity === "warning") {
    return "bg-warn-soft text-warn";
  }

  return "bg-blue-100 text-blue-800";
}

export default function EventFeed() {
  const [alerts, setAlerts] = useState<AlertDto[]>([]);
  const [locations, setLocations] = useState<LocationDto[]>([]);
  const [zones, setZones] = useState<ZoneDto[]>([]);

  const [locationId, setLocationId] = useState("");
  const [zoneId, setZoneId] = useState("");
  const [statusFilter, setStatusFilter] = useState<"active" | "all">(
    "active",
  );
  const [sortBy, setSortBy] = useState<"newest" | "severity">("newest");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [live, setLive] = useState(false);
  const [resolvingId, setResolvingId] = useState<string | null>(null);
  const [reloadToken, setReloadToken] = useState(0);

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

  // Track the live connection so polling can slow down when WS works.
  useEffect(() => {
    return subscribeRealtimeStatus((next) => {
      setLive(next === "connected");
    });
  }, []);

  // Apply alerts pushed by the backend without waiting for a poll.
  useEffect(() => {
    return subscribeRealtime((event) => {
      if (event.type !== "alert.created") {
        return;
      }

      const alert = event.payload as AlertDto;

      if (alert.status !== "active") {
        return;
      }

      if (locationId && alert.location_id !== locationId) {
        return;
      }

      if (zoneId && alert.zone_id !== zoneId) {
        return;
      }

      setAlerts((current) => {
        if (current.some((item) => item.id === alert.id)) {
          return current;
        }

        return [alert, ...current].slice(0, 50);
      });

      setLoading(false);
      setError("");
    });
  }, [locationId, zoneId]);

  // Poll as a fallback; the interval relaxes while WS is connected.
  useEffect(() => {
    let active = true;

    async function loadAlerts() {
      try {
        const data = await fetchAlerts({
          status: statusFilter,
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

    void loadAlerts();

    const interval = window.setInterval(() => {
      void loadAlerts();
    }, live ? 30000 : 5000);

    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, [locationId, zoneId, live, statusFilter, reloadToken]);

  async function handleResolve(alertId: string) {
    setResolvingId(alertId);
    setError("");

    try {
      const updated = await resolveAlert(alertId);

      setAlerts((current) =>
        statusFilter === "active"
          ? current.filter((alert) => alert.id !== alertId)
          : current.map((alert) =>
              alert.id === alertId ? updated : alert,
            ),
      );
    } catch {
      setError("Could not resolve that alert. Try again.");
    } finally {
      setResolvingId(null);
    }
  }

  const visibleAlerts = [...alerts].sort((left, right) => {
    if (sortBy === "severity") {
      const bySeverity =
        severityOrder[left.severity] - severityOrder[right.severity];

      if (bySeverity !== 0) return bySeverity;
    }

    return (
      Date.parse(right.created_at) - Date.parse(left.created_at)
    );
  });

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-semibold text-slate-900">
          Greenhouse Events
        </h2>

        <p className="mt-1 text-sm text-slate-600">
          {live
            ? "Live alerts stream over WebSocket, with a slower poll as a safety net."
            : "Alerts refresh every 5 seconds until the live connection returns."}
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <label className="space-y-1 text-sm">
          <span className="font-medium text-slate-700">
            Location
          </span>

          <select
            value={locationId}
            onChange={(event) => {
              setLoading(true);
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
              setLoading(true);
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

        <label className="space-y-1 text-sm">
          <span className="font-medium text-slate-700">
            Status
          </span>

          <select
            value={statusFilter}
            onChange={(event) => {
              setLoading(true);
              setStatusFilter(
                event.target.value as "active" | "all",
              );
            }}
            className="w-full rounded-lg border border-slate-300 bg-white p-2"
          >
            <option value="active">Active alerts</option>
            <option value="all">All alerts</option>
          </select>
        </label>

        <label className="space-y-1 text-sm">
          <span className="font-medium text-slate-700">
            Sort
          </span>

          <select
            value={sortBy}
            onChange={(event) =>
              setSortBy(
                event.target.value as "newest" | "severity",
              )
            }
            className="w-full rounded-lg border border-slate-300 bg-white p-2"
          >
            <option value="newest">Newest first</option>
            <option value="severity">Severity</option>
          </select>
        </label>
      </div>

      {error && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-error-soft p-3 text-sm text-error"
        >
          <span>{error}</span>

          <button
            type="button"
            onClick={() => {
              setLoading(true);
              setReloadToken((value) => value + 1);
            }}
            className="rounded-md border border-red-300 bg-white px-3 py-1.5 font-medium text-error hover:bg-red-100"
          >
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <PanelSkeleton rows={3} />
      ) : visibleAlerts.length === 0 ? (
        <p className="rounded-lg bg-slate-50 p-4 text-sm text-slate-500">
          {statusFilter === "active"
            ? "No active alerts for the selected filters."
            : "No alerts recorded for the selected filters yet."}
        </p>
      ) : (
        <div
          aria-label="Alert feed"
          className="max-h-[32rem] space-y-3 overflow-y-auto pr-1"
        >
          {visibleAlerts.map((alert) => (
            <article
              key={alert.id}
              data-alert-id={alert.id}
              className={`rounded-lg border border-slate-200 p-4 ${
                alert.status === "resolved" ? "opacity-70" : ""
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap gap-2">
                  <span
                    className={`rounded-full px-3 py-1 text-xs font-semibold ${severityStyle(
                      alert.severity,
                    )}`}
                  >
                    {alert.severity.toUpperCase()}
                  </span>

                  <span
                    className={`rounded-full px-3 py-1 text-xs font-medium ${
                      alert.status === "resolved"
                        ? "bg-slate-100 text-slate-600"
                        : "bg-green-100 text-green-700"
                    }`}
                  >
                    {alert.status}
                  </span>
                </div>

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

              {alert.status === "active" && (
                <div className="mt-3 flex justify-end">
                  <button
                    type="button"
                    disabled={resolvingId === alert.id}
                    onClick={() => void handleResolve(alert.id)}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                  >
                    {resolvingId === alert.id
                      ? "Resolving..."
                      : "Resolve"}
                  </button>
                </div>
              )}
            </article>
          ))}
        </div>
      )}

      {!loading && visibleAlerts.length > 0 && (
        <p className="text-xs text-slate-500">
          Showing {visibleAlerts.length} alerts. Resolving persists to the
          database.
        </p>
      )}
    </div>
  );
}
