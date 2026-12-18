import { json, request } from './client'
import type { CandidateResponse, GiftStatusRequest, ProfileResponse, RegistrationBody, StatusResponse } from './types'
const root = '/api/me'
export const getProfile = () => request<ProfileResponse>(root, {}, 'participant')
export const registerParticipant = (body: RegistrationBody) => request<unknown>(`${root}/register`, json('POST', body), 'participant')
export const updateRegistration = (body: RegistrationBody) => request<unknown>(`${root}/registration`, json('PUT', body), 'participant')
export const addParticipantRestriction = (blockedParticipantId: string) => request<StatusResponse>(`${root}/restrictions`, json('POST', { blocked_participant_id: blockedParticipantId }), 'participant')
export const getCandidates = () => request<CandidateResponse[]>(`${root}/candidates`, {}, 'participant')
export const withdrawParticipant = () => request<StatusResponse>(`${root}/withdraw`, json('POST'), 'participant')
export const getAssignment = () => request<unknown>(`${root}/assignment`, {}, 'participant')
export const updateGiftStatus = (body: GiftStatusRequest) => request<StatusResponse>(`${root}/gift-status`, json('PUT', body), 'participant')
export const getIncomingStatus = () => request<StatusResponse>(`${root}/incoming-status`, {}, 'participant')
export const confirmReceived = () => request<StatusResponse>(`${root}/confirm-received`, json('POST'), 'participant')
