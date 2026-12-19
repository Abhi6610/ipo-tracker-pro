type WSHandler = (event: string, data: unknown) => void;

function deriveWsUrl(): string {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL;
  const apiBase = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1").replace(/\/+$/, "");
  const wsBase = apiBase.replace(/^https:/, "wss:").replace(/^http:/, "ws:");
  return `${wsBase}/ws`;
}

export type WSStatus = "connected" | "reconnecting";

export function connectLiveStream(
  onMessage: WSHandler,
  onStatusChange?: (status: WSStatus) => void
): () => void {
  const WS_URL = deriveWsUrl();
  let ws: WebSocket | null = null;
  let closed = false;
  let retryDelay = 3000;
  let pingTimer: number | undefined;
  let reconnectTimer: number | undefined;

  const connect = () => {
    if (closed) return;
    try {
      ws = new WebSocket(WS_URL);
      ws.onopen = () => {
        retryDelay = 3000;
        onStatusChange?.("connected");
        pingTimer = window.setInterval(() => {
          if (ws?.readyState === WebSocket.OPEN) ws.send("ping");
        }, 30000);
      };
      ws.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(evt.data);
          if (parsed?.event && parsed.event !== "pong") {
            onMessage(parsed.event, parsed.data);
          }
        } catch {
          // ignore malformed messages
        }
      };
      ws.onclose = () => {
        if (pingTimer) window.clearInterval(pingTimer);
        if (!closed) {
          onStatusChange?.("reconnecting");
          reconnectTimer = window.setTimeout(connect, retryDelay);
          retryDelay = Math.min(retryDelay * 1.5, 45000);
        }
      };
      ws.onerror = () => {
        ws?.close();
      };
    } catch {
      if (!closed) {
        onStatusChange?.("reconnecting");
        reconnectTimer = window.setTimeout(connect, retryDelay);
      }
    }
  };

  connect();

  return () => {
    closed = true;
    if (pingTimer) window.clearInterval(pingTimer);
    if (reconnectTimer) window.clearTimeout(reconnectTimer);
    ws?.close();
  };
}
