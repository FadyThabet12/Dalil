import type { AskResponse, Status } from "../types";

const BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
const TIMEOUT_MS = 100_000;   // a little above nginx proxy_read_timeout (90 s) so the server's answer wins the race

export class ApiError extends Error {
  constructor(public status: number, public code: string) { super(code); }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), TIMEOUT_MS);
  let res: Response;
  try { res = await fetch(`${BASE}${path}`, { headers: { "Content-Type": "application/json" }, signal: ctl.signal, ...init }); }
  catch (e) { throw new ApiError(0, (e as Error)?.name === "AbortError" ? "timeout" : "network"); }
  finally { clearTimeout(timer); }
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, body?.error?.code ?? "error");
  return body as T;
}

export const api = {
  ask: (question: string) => call<AskResponse>("/ask", { method: "POST", body: JSON.stringify({ question }) }),
  examples: async (): Promise<string[]> => { try { return (await call<{ examples: string[] }>("/examples")).examples; } catch { return []; } },
  feedback: (rating: "up" | "down", status: Status) => call<void>("/feedback", { method: "POST", body: JSON.stringify({ rating, status }) }),
};

export function errorText(e: unknown, t: { rateLimited: string; unavailable: string; error: string; network?: string; timeout?: string }): string {
  if (e instanceof ApiError) {
    if (e.status === 429) return t.rateLimited;
    if (e.status === 503) return t.unavailable;
    if (e.code === "timeout") return t.timeout ?? t.error;
    if (e.code === "network") return t.network ?? t.error;
  }
  return t.error;
}
