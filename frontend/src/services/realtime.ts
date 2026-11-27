import { API_BASE_URL } from "./api";

export type RealtimeEvent = {
  type: string;
  payload: unknown;
};

export type RealtimeStatus = "connected" | "connecting" | "down";

type EventListener = (event: RealtimeEvent) => void;
type StatusListener = (status: RealtimeStatus) => void;

// One shared socket for the whole app: the header indicator and the
// event feed both subscribe to the same connection.
const eventListeners = new Set<EventListener>();
const statusListeners = new Set<StatusListener>();

let socket: WebSocket | null = null;
let status: RealtimeStatus = "down";
let reconnectAttempts = 0;
let reconnectTimer: number | undefined;
let heartbeatTimer: number | undefined;
let shouldReconnect = true;

function realtimeUrl(): string {
  const url = new URL(API_BASE_URL);

  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  url.pathname = "/api/ws";
  url.search = "";
  url.hash = "";

  return url.toString();
}

function setStatus(next: RealtimeStatus): void {
  if (status === next) {
    return;
  }

  status = next;

  for (const listener of statusListeners) {
    listener(status);
  }
}

function clearHeartbeat(): void {
  window.clearInterval(heartbeatTimer);
  heartbeatTimer = undefined;
}

function startHeartbeat(openSocket: WebSocket): void {
  clearHeartbeat();

  heartbeatTimer = window.setInterval(() => {
    if (openSocket.readyState === WebSocket.OPEN) {
      openSocket.send(JSON.stringify({ type: "ping" }));
    }
  }, 25000);
}

function scheduleReconnect(): void {
  if (!shouldReconnect) {
    return;
  }

  window.clearTimeout(reconnectTimer);

  const delay = Math.min(1000 * 2 ** reconnectAttempts, 15000);
  reconnectAttempts += 1;

  reconnectTimer = window.setTimeout(connect, delay);
}

function connect(): void {
  if (!shouldReconnect) {
    return;
  }

  if (
    socket &&
    (socket.readyState === WebSocket.OPEN ||
      socket.readyState === WebSocket.CONNECTING)
  ) {
    return;
  }

  setStatus("connecting");

  let nextSocket: WebSocket;

  try {
    nextSocket = new WebSocket(realtimeUrl());
  } catch {
    setStatus("down");
    scheduleReconnect();
    return;
  }

  socket = nextSocket;

  nextSocket.onopen = () => {
    reconnectAttempts = 0;
    setStatus("connected");
    startHeartbeat(nextSocket);
  };

  nextSocket.onmessage = (message) => {
    if (typeof message.data !== "string") {
      return;
    }

    let event: RealtimeEvent;

    try {
      event = JSON.parse(message.data) as RealtimeEvent;
    } catch {
      return;
    }

    if (!event || typeof event.type !== "string") {
      return;
    }

    for (const listener of eventListeners) {
      listener(event);
    }
  };

  nextSocket.onerror = () => {
    nextSocket.close();
  };

  nextSocket.onclose = () => {
    clearHeartbeat();

    if (socket === nextSocket) {
      socket = null;
    }

    if (!shouldReconnect) {
      setStatus("down");
      return;
    }

    setStatus("down");
    scheduleReconnect();
  };
}

function releaseIfIdle(): void {
  if (eventListeners.size > 0 || statusListeners.size > 0) {
    return;
  }

  shouldReconnect = false;

  window.clearTimeout(reconnectTimer);
  clearHeartbeat();

  const current = socket;
  socket = null;
  current?.close();

  setStatus("down");
}

export function subscribeRealtime(onEvent: EventListener): () => void {
  eventListeners.add(onEvent);
  shouldReconnect = true;

  connect();

  return () => {
    eventListeners.delete(onEvent);
    releaseIfIdle();
  };
}

export function subscribeRealtimeStatus(
  onStatus: StatusListener,
): () => void {
  statusListeners.add(onStatus);
  onStatus(status);
  shouldReconnect = true;

  connect();

  return () => {
    statusListeners.delete(onStatus);
    releaseIfIdle();
  };
}
