import type { AskResponse, Conversation, ConversationDetail, SourcePassage, User } from "../types/api";

const BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
const KEY = "adip_token";   // sessionStorage: cleared when the tab closes. Prefer httpOnly cookies for production hardening.

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) { super(message); }
}
export const tokenStore = {
  get: () => sessionStorage.getItem(KEY),
  set: (t: string) => sessionStorage.setItem(KEY, t),
  clear: () => sessionStorage.removeItem(KEY),
};

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body) headers.set("Content-Type", "application/json");
  const tok = tokenStore.get();
  if (tok) headers.set("Authorization", `Bearer ${tok}`);
  let res: Response;
  try { res = await fetch(`${BASE}${path}`, { ...init, headers }); }
  catch { throw new ApiError(0, "network", "network"); }
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && tok) { tokenStore.clear(); window.dispatchEvent(new Event("adip:unauthorized")); }
    throw new ApiError(res.status, body?.error?.code ?? "error", body?.error?.message ?? res.statusText);
  }
  return body as T;
}

const post = (b: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(b) });
export const api = {
  register: (email: string, full_name: string, password: string) => request<User>("/auth/register", post({ email, full_name, password })),
  login: (email: string, password: string) => request<{ access_token: string }>("/auth/login", post({ email, password })),
  me: () => request<User>("/auth/me"),
  ask: (question: string, conversation_id?: number) => request<AskResponse>("/chat/ask", post({ question, conversation_id })),
  conversations: () => request<Conversation[]>("/chat/conversations"),
  conversation: (id: number) => request<ConversationDetail>(`/chat/conversations/${id}`),
  deleteConversation: (id: number) => request<void>(`/chat/conversations/${id}`, { method: "DELETE" }),
  source: (pid: string) => request<SourcePassage>(`/sources/${encodeURIComponent(pid)}`),
  feedback: (message_id: number, rating: 1 | -1) => request<unknown>("/feedback", post({ message_id, rating })),
  admin: (what: "metrics" | "rag-status" | "evaluation") => request<Record<string, unknown>>(`/admin/${what}`),
};

export function errorText(e: unknown, t: { rateLimited: string; unavailable: string; genericError: string }): string {
  if (e instanceof ApiError) {
    if (e.status === 429) return t.rateLimited;
    if (e.status === 503) return t.unavailable;
    if (e.status > 0 && e.status < 500 && e.message) return e.message;
  }
  return t.genericError;
}
