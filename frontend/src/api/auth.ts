import { json, request } from './client'; import type { User } from './types';
export const signup = (full_name: string, email: string, phone: string) => request<{ status: string }>('/api/auth/signup', json('POST', { full_name, email, phone }));
export const login = (email: string) => request<{ status: string }>('/api/auth/login', json('POST', { email }));
export const verify = (email: string, code: string) => request<{ token: string }>('/api/auth/verify', json('POST', { email, code }));
export const logout = () => request<{ status: string }>('/api/auth/logout', json('POST'));
export const me = () => request<User>('/api/auth/me');
export const updateMe = (full_name: string, phone: string, avatar: User['avatar']) => request<User>('/api/auth/me', { ...json('PUT', { full_name, phone, avatar }) });
