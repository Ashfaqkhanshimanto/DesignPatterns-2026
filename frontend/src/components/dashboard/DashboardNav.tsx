import { useEffect, useState } from "react";

const sections = [
  { id: "sensors", label: "Sensors" },
  { id: "devices", label: "Devices" },
  { id: "configuration", label: "Configuration" },
  { id: "automation", label: "Automation" },
  { id: "overview", label: "Overview" },
  { id: "history", label: "History" },
  { id: "controls", label: "Controls" },
  { id: "events", label: "Events" },
] as const;

export default function DashboardNav() {
  const [active, setActive] = useState<string>(sections[0].id);

  useEffect(() => {
    function updateActive() {
      let current: string = sections[0].id;

      for (const section of sections) {
        const element = document.getElementById(section.id);

        if (element && element.getBoundingClientRect().top <= 140) {
          current = section.id;
        }
      }

      const nearBottom =
        window.innerHeight + window.scrollY >=
        document.documentElement.scrollHeight - 8;

      if (nearBottom) {
        current = sections[sections.length - 1].id;
      }

      setActive(current);
    }

    updateActive();

    window.addEventListener("scroll", updateActive, {
      passive: true,
    });
    window.addEventListener("resize", updateActive);

    return () => {
      window.removeEventListener("scroll", updateActive);
      window.removeEventListener("resize", updateActive);
    };
  }, []);

  return (
    <nav
      aria-label="Dashboard sections"
      className="sticky top-0 z-30 overflow-x-auto rounded-xl border border-slate-200 bg-white/95 px-2 py-2 shadow-sm backdrop-blur"
    >
      <ul className="flex gap-1">
        {sections.map((section) => {
          const isActive = section.id === active;

          return (
            <li key={section.id}>
              <a
                href={`#${section.id}`}
                aria-current={isActive ? "location" : undefined}
                className={`block whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-green-700 text-white"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                {section.label}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
