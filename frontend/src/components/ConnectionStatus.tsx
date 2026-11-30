import { useEffect, useState } from "react";

import {
  subscribeRealtimeStatus,
  type RealtimeStatus,
} from "../services/realtime";

const styles: Record<
  RealtimeStatus,
  { dot: string; badge: string; label: string }
> = {
  connected: {
    dot: "bg-green-500",
    badge: "bg-ok-soft text-ok",
    label: "Live",
  },
  connecting: {
    dot: "bg-amber-500",
    badge: "bg-warn-soft text-warn",
    label: "Connecting",
  },
  down: {
    dot: "bg-red-500",
    badge: "bg-error-soft text-error",
    label: "Live down",
  },
};

export default function ConnectionStatus() {
  const [status, setStatus] =
    useState<RealtimeStatus>("connecting");

  useEffect(() => {
    return subscribeRealtimeStatus(setStatus);
  }, []);

  const style = styles[status];

  return (
    <span
      role="status"
      aria-live="polite"
      title={`WebSocket: ${status}`}
      className={`flex items-center gap-2 rounded-full px-3 py-1 text-sm font-medium ${style.badge}`}
    >
      <span className={`h-2 w-2 rounded-full ${style.dot}`} />
      {style.label}
    </span>
  );
}
