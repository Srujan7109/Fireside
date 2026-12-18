export class ApiError extends Error {
  readonly status: number
  constructor(message: string, status: number) { super(message); this.name = 'ApiError'; this.status = status }
}
const baseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')
type AuthKind = 'organizer' | 'participant'
export async function request<T>(path: string, options: RequestInit = {}, auth?: AuthKind): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const id = auth === 'organizer' ? localStorage.getItem('organizerId') : null
  const token = auth === 'participant' ? sessionStorage.getItem('inviteToken') : null
  if (id) headers.set('X-Organizer-Id', id)
  if (token) headers.set('X-Invite-Token', token)
  const response = await fetch(`${baseUrl}${path}`, { ...options, headers })
  if (!response.ok) {
    let message = response.statusText || 'Request failed'
    try { const body = await response.json() as { error?: string; message?: string }; message = [body.error, body.message].filter(Boolean).join(': ') || message } catch { /* keep status text */ }
    throw new ApiError(message, response.status)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}
export const json = (method: string, body?: unknown): RequestInit => ({ method, ...(body === undefined ? {} : { body: JSON.stringify(body) }) })
