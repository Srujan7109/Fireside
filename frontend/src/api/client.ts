export class ApiError extends Error { readonly status: number; constructor(message: string, status: number) { super(message); this.name = 'ApiError'; this.status = status } }
const base = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '');
export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers); const token = localStorage.getItem('token');
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  if (token) headers.set('Authorization', `Bearer ${token}`);
  const response = await fetch(`${base}${path}`, { ...init, headers });
  if (!response.ok) {
    let message = response.statusText || 'Something went wrong.';
    try { const body: unknown = await response.json(); if (typeof body === 'object' && body) { const b = body as Record<string, unknown>; message = String(b.detail ?? b.message ?? b.error ?? message); } } catch { /* retain status message */ }
    if (response.status === 401) { localStorage.removeItem('token'); window.dispatchEvent(new Event('session-expired')); if (location.pathname !== '/auth') location.assign('/auth'); }
    throw new ApiError(message, response.status);
  }
  return response.status === 204 ? undefined as T : response.json() as Promise<T>;
}
export const json = (method: string, body?: unknown): RequestInit => ({ method, ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
