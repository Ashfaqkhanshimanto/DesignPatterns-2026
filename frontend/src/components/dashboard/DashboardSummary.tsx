import { useEffect, useRef, useState } from "react";

import {
  fetchAlerts,
  fetchDevices,
  fetchLocations,
  fetchSensors,
  type AlertDto,
} from "../../services/api";
import { subscribeRealtime } from "../../services/realtime";

type Stats = {
  locations: number;
  sensors: number;
  actuators: number;
  alerts: number;
  alertsCapped: boolean;
  critical: number;
};

const cards = [
  { key: "locations", label: "Locations", href: "#configuration" },
  { key: "sensors", label: "Sensors", href: "#sensors" },
  { key: "actuators", label: "Actuators", href: "#controls" },
  { key: "alerts", label: "Active alerts", href: "#events" },
] as const;

export default function DashboardSummary() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [failed, setFailed] = useState(false);
  const seenAlertIds = useRef<Set<string>>(new Set());

  useEffect(() => {
    let active = true;

    async function loadSummary() {
      try {
        const [locations, sensors, devices, alerts] = await Promise.all([
          fetchLocations(),
          fetchSensors(),
          fetchDevices(),
          fetchAlerts({ status: "active", limit: 200 }),
        ]);

        if (!active) return;

        seenAlertIds.current = new Set(
          alerts.map((alert) => alert.id),
        );

        setStats({
          locations: locations.length,
          sensors: sensors.length,
          actuators: devices.filter(
            (device) => device.role === "actuator",
          ).length,
          alerts: alerts.length,
          alertsCapped: alerts.length >= 200,
          critical: alerts.filter(
            (alert) => alert.severity === "critical",
          ).length,
        });

        setFailed(false);
      } catch {
        if (active) {
          setStats(null);
          setFailed(true);
        }
      }
    }

    void loadSummary();

    return () => {
      active = false;
    };
  }, []);

  // Keep the alert tile in step with pushed alerts.
  useEffect(() => {
    return subscribeRealtime((event) => {
      if (event.type !== "alert.created") return;

      const alert = event.payload as AlertDto;

      if (
        alert.status !== "active" ||
        seenAlertIds.current.has(alert.id)
      ) {
        return;
      }

      seenAlertIds.current.add(alert.id);

      setStats((current) =>
        current
          ? {
              ...current,
              alerts: current.alerts + 1,
              critical:
                current.critical +
                (alert.severity === "critical" ? 1 : 0),
            }
          : current,
      );
    });
  }, []);

  return (
    <section aria-label="Greenhouse summary" className="space-y-3">
      <div className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
        {cards.map((card) => (
          <a
            key={card.key}
            href={card.href}
            title={
              card.key === "alerts" && stats?.alertsCapped
                ? "Showing the first 200 active alerts"
                : undefined
            }
            className="group rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition-colors hover:border-green-300 hover:bg-green-50/40 focus:outline-none focus-visible:ring-2 focus-visible:ring-green-600"
          >
            <p className="text-sm font-medium text-slate-500">
              {card.label}
            </p>

            {stats ? (
              <p className="mt-2 text-3xl font-bold tracking-tight text-slate-900 group-hover:text-green-800">
                {stats[card.key]}
                {card.key === "alerts" && stats.alertsCapped ? "+" : ""}
              </p>
            ) : (
              <p
                aria-label="Loading"
                className="mt-3 h-8 w-14 animate-pulse rounded bg-slate-200"
              />
            )}

            {card.key === "alerts" && stats && stats.critical > 0 && (
              <p className="mt-1 text-xs font-semibold text-red-700">
                {stats.critical} critical
              </p>
            )}
          </a>
        ))}
      </div>

      {failed && (
        <p className="text-sm text-amber-700">
          Summary unavailable while the API is offline.
        </p>
      )}
    </section>
  );
}
