import { Link } from "react-router-dom";

import { API_BASE_URL } from "../services/api";

const features = [
  {
    title: "Sensors & readings",
    body: "Add moisture or light sensors, take manual readings, and tune automatic sampling intervals.",
  },
  {
    title: "Devices & zones",
    body: "Provision simulation or edge device families and assign them to greenhouse zones.",
  },
  {
    title: "Automation",
    body: "Save conservative or aggressive irrigation strategies and evaluate them per location.",
  },
  {
    title: "Commands & alerts",
    body: "Run commands allowed by each actuator's state and watch alerts arrive over WebSocket.",
  },
];

const highlights = [
  "WebSocket alerts with polling fallback",
  "PostgreSQL history for every reading",
  "State-checked actuator commands",
  "Pluggable irrigation strategies",
];

export default function HomePage() {
  return (
    <div className="space-y-10">
      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="grid gap-8 p-6 sm:p-10 lg:grid-cols-[1.4fr_1fr] lg:items-center">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-green-700">
              Design Patterns 2026
            </p>

            <h1 className="mt-3 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
              Smart Greenhouse Control System
            </h1>

            <p className="mt-4 max-w-2xl text-lg text-slate-600">
              A full-stack greenhouse simulator built phase by phase:
              sensors and actuators, zone configuration, irrigation
              strategies, state-checked commands, and a live alert feed.
            </p>

            <div className="mt-7 flex flex-wrap gap-3">
              <Link
                to="/dashboard"
                className="rounded-lg bg-green-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-green-800"
              >
                Open dashboard
              </Link>

              <a
                href={`${API_BASE_URL}/scalar`}
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-slate-300 px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-100"
              >
                API reference
              </a>
            </div>
          </div>

          <ul className="space-y-3 rounded-xl bg-slate-50 p-5 text-sm text-slate-700">
            {highlights.map((highlight) => (
              <li key={highlight} className="flex items-center gap-3">
                <span
                  aria-hidden="true"
                  className="h-2 w-2 shrink-0 rounded-full bg-green-500"
                />

                {highlight}
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section aria-labelledby="capabilities-heading" className="space-y-4">
        <h2
          id="capabilities-heading"
          className="text-xl font-semibold text-slate-900"
        >
          What you can do
        </h2>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {features.map((feature) => (
            <article
              key={feature.title}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <h3 className="font-semibold text-slate-900">
                {feature.title}
              </h3>

              <p className="mt-2 text-sm text-slate-600">
                {feature.body}
              </p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
