import { useEffect, useState } from "react";

import ReadingChart from "../../components/charts/ReadingChart";
import { Skeleton } from "../../components/ui/Skeleton";
import {
  fetchDevices,
  fetchSensorReadingsRange,
  type DeviceDto,
  type ReadingDto,
} from "../../services/api";

const ranges = [
  { key: "1h", label: "1 hour", milliseconds: 60 * 60 * 1000 },
  { key: "24h", label: "24 hours", milliseconds: 24 * 60 * 60 * 1000 },
  { key: "7d", label: "7 days", milliseconds: 7 * 24 * 60 * 60 * 1000 },
] as const;

type RangeKey = (typeof ranges)[number]["key"];

export default function MoistureChart() {
  const [sensors, setSensors] = useState<DeviceDto[]>([]);
  const [sensorId, setSensorId] = useState("");
  const [range, setRange] = useState<RangeKey>("24h");

  const [readings, setReadings] = useState<ReadingDto[]>([]);
  const [windowRange, setWindowRange] = useState<{
    from: Date;
    to: Date;
  } | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadToken, setReloadToken] = useState(0);

  useEffect(() => {
    let active = true;

    fetchDevices(undefined, "sensor")
      .then((devices) => {
        if (!active) return;

        const moistureSensors = devices.filter((device) =>
          device.device_type.includes("moisture"),
        );

        setSensors(moistureSensors);
        setSensorId(moistureSensors[0]?.id ?? "");

        if (moistureSensors.length === 0) {
          setLoading(false);
        }
      })
      .catch(() => {
        if (!active) return;

        setError("Could not load moisture sensors.");
        setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!sensorId) return;

    const definition = ranges.find((item) => item.key === range);

    if (!definition) return;

    const to = new Date();
    const from = new Date(to.getTime() - definition.milliseconds);

    let active = true;

    setLoading(true);
    setError("");
    setWindowRange({ from, to });

    fetchSensorReadingsRange(
      sensorId,
      from.toISOString(),
      to.toISOString(),
      500,
    )
      .then((data) => {
        if (active) setReadings(data);
      })
      .catch((caught) => {
        if (!active) return;

        setReadings([]);
        setError(
          caught instanceof Error
            ? caught.message
            : "Could not load readings for this range.",
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [sensorId, range, reloadToken]);

  const selected = sensors.find((sensor) => sensor.id === sensorId);
  const configuredUnit = selected?.default_config.unit;
  const unit =
    typeof configuredUnit === "string"
      ? configuredUnit
      : readings[0]?.unit ?? "vwc";

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-2xl font-semibold text-slate-900">
            Moisture History
          </h2>

          <p className="mt-1 text-sm text-slate-600">
            Historical readings from the database for the selected window.
          </p>
        </div>

        <div
          role="group"
          aria-label="Chart time range"
          className="inline-flex rounded-lg border border-slate-200 bg-white p-1"
        >
          {ranges.map((item) => (
            <button
              key={item.key}
              type="button"
              aria-pressed={range === item.key}
              onClick={() => setRange(item.key)}
              className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                range === item.key
                  ? "bg-green-700 text-white"
                  : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <label className="space-y-1 text-sm">
          <span className="font-medium text-slate-700">
            Moisture sensor
          </span>

          <select
            value={sensorId}
            onChange={(event) => setSensorId(event.target.value)}
            disabled={sensors.length === 0}
            className="w-full rounded-lg border border-slate-300 bg-white p-2 disabled:bg-slate-100"
          >
            {sensors.length === 0 && (
              <option value="">No moisture sensors available</option>
            )}

            {sensors.map((sensor) => (
              <option key={sensor.id} value={sensor.id}>
                {sensor.display_name}
              </option>
            ))}
          </select>
        </label>

        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
          <p className="text-sm text-slate-500">
            Readings in window
          </p>

          <p className="mt-1 text-2xl font-bold text-slate-900">
            {loading ? "—" : readings.length}
          </p>
        </div>
      </div>

      {error && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-red-50 p-3 text-sm text-red-700"
        >
          <span>{error}</span>

          <button
            type="button"
            onClick={() => setReloadToken((value) => value + 1)}
            className="rounded-md border border-red-300 bg-white px-3 py-1.5 font-medium text-red-700 hover:bg-red-100"
          >
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <div role="status" aria-label="Loading chart" className="space-y-3">
          <Skeleton className="h-48 w-full" />
          <Skeleton className="h-3 w-1/2" />
        </div>
      ) : sensors.length === 0 ? (
        <p className="rounded-lg border border-dashed border-slate-300 bg-slate-50 p-6 text-sm text-slate-500">
          No moisture sensors are configured yet. Add one in the Sensors
          section to see history.
        </p>
      ) : (
        <ReadingChart
          readings={readings}
          unit={unit}
          emptyMessage="No readings in this range."
        />
      )}

      {windowRange && !loading && sensors.length > 0 && (
        <p className="text-xs text-slate-500">
          Window {windowRange.from.toLocaleString()} –{" "}
          {windowRange.to.toLocaleString()} · oldest to newest
        </p>
      )}

    </div>
  );
}
