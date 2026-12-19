const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1").replace(/\/+$/, "");

export const TOKEN_KEY = "ipo_tracker_access_token";
export const REFRESH_KEY = "ipo_tracker_refresh_token";

// Generous timeout to handle Render Free cold starts (~30-60s after inactivity)
const REQUEST_TIMEOUT_MS = 65_000;
const RETRYABLE_STATUSES = new Set([502, 503, 504]);

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getAccessToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setTokens(access: string, refresh: string): void {
  localStorage.setItem(TOKEN_KEY, access);
  localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearTokens(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

async function fetchWithColdStartRetry(url: string, options: RequestInit, retries = 1): Promise<Response> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const res = await fetch(url, { ...options, signal: controller.signal });
    if (RETRYABLE_STATUSES.has(res.status) && retries > 0) {
      await new Promise((r) => window.setTimeout(r, 2500));
      return fetchWithColdStartRetry(url, options, retries - 1);
    }
    return res;
  } catch (err) {
    if (retries > 0) {
      await new Promise((r) => window.setTimeout(r, 2500));
      return fetchWithColdStartRetry(url, options, retries - 1);
    }
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError(504, "Server took too long to wake up. Please wait a moment and try again.");
    }
    throw new ApiError(0, "Unable to reach the backend API. If hosted on Render Free, it may be waking from sleep—please retry.");
  } finally {
    window.clearTimeout(timer);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getAccessToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetchWithColdStartRetry(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && !path.startsWith("/auth/login")) {
    const refresh = localStorage.getItem(REFRESH_KEY);
    if (refresh && !path.startsWith("/auth/refresh")) {
      const refRes = await fetchWithColdStartRetry(`${API_BASE_URL}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refresh }),
      }, 0);
      if (refRes.ok) {
        const data = await refRes.json();
        setTokens(data.access_token, data.refresh_token);
        headers.Authorization = `Bearer ${data.access_token}`;
        const retry = await fetchWithColdStartRetry(`${API_BASE_URL}${path}`, { ...options, headers }, 0);
        if (retry.ok) return retry.json();
      } else {
        clearTokens();
      }
    }
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      message = errBody.detail || errBody.message || message;
    } catch {
      // ignore json parse error
    }
    throw new ApiError(res.status, message);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  get: <T>(path: string) => request<T>(path, { method: "GET" }),
  post: <T>(path: string, body?: unknown) =>
    request<T>(path, { method: "POST", body: body !== undefined ? JSON.stringify(body) : undefined }),
  put: <T>(path: string, body?: unknown) =>
    request<T>(path, { method: "PUT", body: body !== undefined ? JSON.stringify(body) : undefined }),
  del: <T>(path: string) => request<T>(path, { method: "DELETE" }),
};
