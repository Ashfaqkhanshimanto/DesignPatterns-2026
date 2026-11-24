
export type RealtimeEvent = {
  type: string;
  payload: unknown;
};

export function subscribeRealtime(
  _onEvent: (event: RealtimeEvent) => void,
): () => void {
  // Phase 11: No WebSocket connection yet.
  // Phase 12 will replace this stub with the
  // dashboard WebSocket subscription.

  return () => {
    // No connection to close in Phase 11.
  };
}
