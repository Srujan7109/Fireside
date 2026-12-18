export interface EventCreateRequest { name: string; budget: number; registration_deadline: string; dispatch_deadline: string; exchange_date: string }
export interface EventResponse extends EventCreateRequest { id: string; organizer_id: string; state: string }
export interface InviteRequest { name: string; email: string }
export interface InviteResponse { invite_token: string; invite_url: string }
export interface ParticipantResponse { id: string; name: string; email: string; status: string; registered: boolean }
export interface SummaryResponse { invited: number; registered: number; incomplete: number; withdrawn: number }
export interface RestrictionRequest { a: string; b: string; mutual?: boolean }
export interface RestrictionResponse { a: string; b: string; mutual: boolean }
export interface ValidationResponse { valid: boolean; message: string | null; details: string[] }
export interface DrawResponse { status: string; assignment_count: number | null; version: number | null }
export interface StateResponse { state: string }
export interface RecoveryResponse { summary: Record<string, number | string | boolean | null> }
export interface AuditResponse { action: string; actor: string | null; timestamp: string }
export type RegistrationBody = Record<string, unknown>
export interface ProfileResponse { participant_id: string; full_name: string; event_name: string; budget: number; registration_deadline: string; dispatch_deadline: string; exchange_date: string; event_state: string; status: string }
export interface CandidateResponse { participant_id: string; full_name: string }
export interface GiftStatusRequest { status: string; courier_name?: string | null; tracking_number?: string | null; tracking_url?: string | null; expected_delivery?: string | null }
export interface StatusResponse { status: string }
