export interface User { user_id: string; full_name: string; email: string; phone: string; avatar: AvatarConfig; created_at: string }
export interface AvatarConfig { face: string; skin: string; hair: string; hairColor: string; outfit: string; outfitColor: string; accessory: string; expression: string }
export interface Event { id: string; name: string; organizer_id: string; state: string; budget: number; registration_deadline: string; dispatch_deadline: string; exchange_date: string; theme: string; role: string; seat_count: number; seats_filled: number; next_deadline?: string | null }
export interface Seat { seat_index: number; status: 'EMPTY' | 'INVITED' | 'JOINED' | 'WITHDRAWN'; name: string | null; avatar: AvatarConfig | null; is_me: boolean; participant_id?: string }
export interface EventCreate { name: string; budget: number; registration_deadline: string; dispatch_deadline: string; exchange_date: string; seat_count?: number; theme?: string }
export interface Invite { name: string; email?: string | null }
export interface Participant { id: string; name: string; email: string; status: string; registered: boolean }
export interface Restriction { a: string; b: string; mutual: boolean }
export interface Profile { participant_id: string; full_name: string; event_name: string; budget: number; registration_deadline: string; dispatch_deadline: string; exchange_date: string; event_state: string; status: string }
export interface Candidate { seat_index: number; name: string; avatar: AvatarConfig | null; participant_id?: string }
export interface GiftStatus { status: string; courier_name?: string | null; tracking_number?: string | null; tracking_url?: string | null; expected_delivery?: string | null }
export interface Audit { action: string; actor: string | null; timestamp: string }
export interface ApiState { state: string }
