import type { ReactNode } from "react";

import EventFeed from "../components/alerts/EventFeed";
import CommandPanel from "../components/commands/CommandPanel";
import DashboardNav from "../components/dashboard/DashboardNav";
import DashboardSummary from "../components/dashboard/DashboardSummary";
import OverviewPanel from "../components/overview/OverviewPanel";
import StrategyPanel from "../features/automation/StrategyPanel";
import DeviceList from "../features/devices/DeviceList";
import ExecutionLog from "../features/devices/ExecutionLog";
import LocationConfiguration from "../features/locations/LocationConfiguration";
import MoistureChart from "../features/sensors/MoistureChart";
import SensorList from "../features/sensors/SensorList";

function DashboardCard({
  id,
  children,
}: {
  id: string;
  children: ReactNode;
}) {
  return (
    <div
      id={id}
      className="scroll-mt-20 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
    >
      {children}
    </div>
  );
}

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-green-700">
            Greenhouse control
          </p>

          <h1 className="mt-1 text-3xl font-bold tracking-tight text-slate-900">
            Dashboard
          </h1>

          <p className="mt-2 max-w-2xl text-slate-600">
            Monitor devices and readings, tune automation, run commands,
            and follow live alerts from one place.
          </p>
        </div>

        <a
          href="#events"
          className="rounded-lg bg-green-700 px-4 py-2 text-sm font-medium text-white hover:bg-green-800"
        >
          View live events
        </a>
      </header>

      <DashboardSummary />

      <DashboardNav />

      <div className="space-y-6">
        {/* Phase 2 - Sensors */}
        <DashboardCard id="sensors">
          <SensorList />
        </DashboardCard>

        {/* Phase 3 - Devices */}
        <DashboardCard id="devices">
          <DeviceList />
        </DashboardCard>

        {/* Phase 4 - Location Configuration */}
        <DashboardCard id="configuration">
          <LocationConfiguration />
        </DashboardCard>

        {/* Phase 6 - Strategy Pattern */}
        <DashboardCard id="automation">
          <StrategyPanel />
        </DashboardCard>

        {/* Phase 7 - Facade Pattern */}
        <DashboardCard id="overview">
          <OverviewPanel />
        </DashboardCard>

        {/* Phase 13 - Historical chart */}
        <DashboardCard id="history">
          <MoistureChart />
        </DashboardCard>

        {/* Phase 10 - Command Pattern */}
        <DashboardCard id="controls">
          <div className="space-y-8">
            <CommandPanel />

            {/* Phase 9 - Decorator Pattern */}
            <div className="border-t border-slate-200 pt-8">
              <ExecutionLog />
            </div>
          </div>
        </DashboardCard>

        {/* Phase 11 - Observer Pattern */}
        <DashboardCard id="events">
          <EventFeed />
        </DashboardCard>
      </div>
    </div>
  );
}
