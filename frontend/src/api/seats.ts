import { json, request } from './client';
export const claimSeat = (token: string) => request<{ seat_index: number; participant_id: string }>('/api/invites/claim', json('POST', { token }));
