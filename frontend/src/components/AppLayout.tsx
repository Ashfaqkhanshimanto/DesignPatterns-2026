import { Link, NavLink, Outlet } from "react-router-dom";

import ConnectionStatus from "./ConnectionStatus";
import HealthStatus from "./HealthStatus";

function navClass({ isActive }: { isActive: boolean }) {
  return `rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
    isActive
      ? "bg-green-100 text-green-800"
      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
  }`;
}

export default function AppLayout() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-white focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-slate-900 focus:shadow-lg"
      >
        Skip to content
      </a>

      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-6 gap-y-3 px-4 py-4 sm:px-6">
          <Link
            to="/"
            className="flex items-center gap-3 rounded-lg focus:outline-none focus-visible:ring-2 focus-visible:ring-green-600"
          >
            <span
              aria-hidden="true"
              className="flex h-10 w-10 items-center justify-center rounded-xl bg-green-700 text-sm font-bold text-white"
            >
              SG
            </span>

            <span>
              <span className="block text-xl font-bold leading-tight tracking-tight">
                Smart Greenhouse
              </span>

              <span className="block text-sm text-slate-500">
                Design Patterns 2026
              </span>
            </span>
          </Link>

          <div className="flex flex-wrap items-center gap-3">
            <nav aria-label="Main" className="flex items-center gap-1">
              <NavLink to="/" end className={navClass}>
                Home
              </NavLink>

              <NavLink to="/dashboard" className={navClass}>
                Dashboard
              </NavLink>
            </nav>

            <div className="flex flex-wrap items-center gap-2 sm:border-l sm:border-slate-200 sm:pl-3">
              <ConnectionStatus />
              <HealthStatus />
            </div>
          </div>
        </div>
      </header>

      <main
        id="main-content"
        className="mx-auto max-w-7xl px-4 py-8 sm:px-6"
      >
        <Outlet />
      </main>
    </div>
  );
}
