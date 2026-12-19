from threading import Lock

from app.core.errors import ConflictError, DuplicateError
from app.domain.enums import EventState, ProposalStatus
from app.domain.models import Assignment, AuditEntry, Event, Participant, RecoveryProposal, Restriction, User, OtpChallenge, Session
from app.repositories.base import Repository


class InMemoryRepository(Repository):
    def __init__(self) -> None:
        self._events: dict[str, Event] = {}
        self._participants: dict[str, Participant] = {}
        self._restrictions: dict[str, list[Restriction]] = {}
        self._assignments: dict[tuple[str, str, int], Assignment] = {}
        self._proposals: dict[str, RecoveryProposal] = {}
        self._audit: dict[str, list[AuditEntry]] = {}
        self._users: dict[str, User] = {}
        self._otps: dict[str, OtpChallenge] = {}
        self._sessions: dict[str, Session] = {}
        self._lock = Lock()

    @staticmethod
    def _email(email: str) -> str:
        return email.strip().lower()

    @staticmethod
    def _phone(phone: str) -> str:
        value = phone.strip()
        return ("+" if value.startswith("+") else "") + "".join(c for c in value if c.isdigit())

    def save_user(self, user: User) -> User:
        with self._lock:
            email, phone = self._email(user.email), self._phone(user.phone)
            if any(u.user_id != user.user_id and self._email(u.email) == email for u in self._users.values()):
                raise DuplicateError("Email already exists")
            if any(u.user_id != user.user_id and self._phone(u.phone) == phone for u in self._users.values()):
                raise DuplicateError("Phone already exists")
            user.email, user.phone = email, phone
            self._users[user.user_id] = user
            return user

    def get_user(self, user_id: str) -> User | None:
        return self._users.get(user_id)

    def find_user_by_email(self, email: str) -> User | None:
        normalized = self._email(email)
        return next((u for u in self._users.values() if u.email == normalized), None)

    def find_user_by_phone(self, phone: str) -> User | None:
        normalized = self._phone(phone)
        return next((u for u in self._users.values() if self._phone(u.phone) == normalized), None)

    def save_otp(self, otp: OtpChallenge) -> OtpChallenge:
        otp.email = self._email(otp.email)
        self._otps[otp.email] = otp
        return otp

    def get_otp(self, email: str) -> OtpChallenge | None:
        return self._otps.get(self._email(email))

    def delete_otp(self, email: str) -> None:
        self._otps.pop(self._email(email), None)

    def save_session(self, session: Session) -> Session:
        self._sessions[session.token_hash] = session
        return session

    def get_session_by_hash(self, token_hash: str) -> Session | None:
        return self._sessions.get(token_hash)

    def delete_session(self, token_hash: str) -> None:
        self._sessions.pop(token_hash, None)

    def save_event(self, event: Event, expected_version: int | None = None) -> Event:
        with self._lock:
            current = self._events.get(event.id)
            if expected_version is not None and (current is None or current.version != expected_version):
                raise ConflictError("Event version mismatch")
            event.version = current.version + 1 if current else max(event.version, 1)
            self._events[event.id] = event
            return event

    def get_event(self, event_id: str) -> Event | None:
        return self._events.get(event_id)

    def list_events_by_organizer(self, organizer_id: str) -> list[Event]:
        return [event for event in self._events.values() if event.organizer_id == organizer_id]

    def list_events_for_user(self, user_id: str) -> list[tuple[Event, str]]:
        result = [(e, "organizer") for e in self._events.values() if e.organizer_id == user_id]
        result.extend((e, "participant") for e in self._events.values()
                      if self.find_participant_by_user(e.id, user_id) is not None and e.organizer_id != user_id)
        return result

    def list_events_in_state(self, state: EventState) -> list[Event]:
        return [event for event in self._events.values() if event.state == state]

    def save_participant(self, participant: Participant) -> Participant:
        with self._lock:
            if not 1 <= participant.seat_index <= self._events[participant.event_id].seat_count:
                raise ValueError("Seat index is outside the event seats")
            for current in self._participants.values():
                if current.id != participant.id and current.event_id == participant.event_id:
                    if current.seat_index == participant.seat_index:
                        raise DuplicateError("Seat is already occupied")
                    if participant.user_id and current.user_id == participant.user_id:
                        raise DuplicateError("User already has a seat in this event")
            self._participants[participant.id] = participant
            return participant

    def find_participant_by_user(self, event_id: str, user_id: str) -> Participant | None:
        return next((p for p in self._participants.values()
                     if p.event_id == event_id and p.user_id == user_id), None)

    def get_participant(self, participant_id: str) -> Participant | None:
        return self._participants.get(participant_id)

    def list_participants(self, event_id: str) -> list[Participant]:
        return [p for p in self._participants.values() if p.event_id == event_id]

    def find_participant_by_email(self, event_id: str, email: str) -> Participant | None:
        normalized = email.casefold()
        return next((p for p in self._participants.values()
                     if p.event_id == event_id and p.email.casefold() == normalized), None)

    def find_participant_by_token_hash(self, hash: str) -> Participant | None:
        return next((p for p in self._participants.values() if p.invite_token_hash == hash), None)

    def add_restriction(self, event_id: str, restriction: Restriction) -> None:
        with self._lock:
            bucket = self._restrictions.setdefault(event_id, [])
            if any(r.giver_id == restriction.giver_id and r.recipient_id == restriction.recipient_id for r in bucket):
                raise DuplicateError("Restriction already exists")
            bucket.append(restriction)

    def list_restrictions(self, event_id: str) -> list[Restriction]:
        return list(self._restrictions.get(event_id, []))

    def remove_restriction(self, event_id: str, giver_id: str, recipient_id: str) -> None:
        self._restrictions[event_id] = [
            r for r in self._restrictions.get(event_id, [])
            if (r.giver_id, r.recipient_id) != (giver_id, recipient_id)
        ]

    def commit_draw(self, event: Event, expected_version: int, assignments: list[Assignment], audit_entry: AuditEntry) -> None:
        with self._lock:
            current = self._events.get(event.id)
            if current is None or current.version != expected_version:
                raise ConflictError("Event version mismatch")
            keys = [(a.event_id, a.giver_id, a.version) for a in assignments]
            if len(set(keys)) != len(keys) or any(key in self._assignments for key in keys):
                raise DuplicateError("Assignment already exists")
            event.version = expected_version + 1
            self._events[event.id] = event
            for assignment in assignments:
                self._assignments[(assignment.event_id, assignment.giver_id, assignment.version)] = assignment
            self._audit.setdefault(audit_entry.event_id, []).append(audit_entry)

    def save_proposal(self, proposal: RecoveryProposal) -> RecoveryProposal:
        with self._lock:
            if proposal.proposal_id in self._proposals:
                raise DuplicateError("Proposal already exists")
            if proposal.status == ProposalStatus.PENDING and self.get_pending_proposal(proposal.event_id):
                raise ConflictError("A pending proposal already exists")
            self._proposals[proposal.proposal_id] = proposal
            return proposal

    def get_proposal(self, proposal_id: str) -> RecoveryProposal | None:
        return self._proposals.get(proposal_id)

    def get_pending_proposal(self, event_id: str) -> RecoveryProposal | None:
        return next((p for p in self._proposals.values()
                     if p.event_id == event_id and p.status == ProposalStatus.PENDING), None)

    def latest_assignment_version(self, event_id: str) -> int:
        return max((a.version for a in self._assignments.values() if a.event_id == event_id), default=0)

    def commit_recovery(
        self, event: Event, expected_version: int, proposal: RecoveryProposal,
        new_assignments: list[Assignment], new_version: int, audit_entry: AuditEntry,
    ) -> None:
        with self._lock:
            current = self._events.get(event.id)
            stored_proposal = self._proposals.get(proposal.proposal_id)
            if current is None or current.version != expected_version:
                raise ConflictError("Event version mismatch")
            if stored_proposal is None or stored_proposal.status != ProposalStatus.PENDING:
                raise ConflictError("Proposal is not pending")
            keys = [(a.event_id, a.giver_id, new_version) for a in new_assignments]
            if len(set(keys)) != len(keys) or any(key in self._assignments for key in keys):
                raise DuplicateError("Assignment already exists")
            event.version = expected_version + 1
            self._events[event.id] = event
            for assignment in new_assignments:
                assignment.version = new_version
                self._assignments[(assignment.event_id, assignment.giver_id, new_version)] = assignment
            stored_proposal.status = ProposalStatus.APPROVED
            self._audit.setdefault(audit_entry.event_id, []).append(audit_entry)

    def get_assignment_for_giver(self, event_id: str, giver_id: str) -> Assignment | None:
        latest = self.latest_assignment_version(event_id)
        return self._assignments.get((event_id, giver_id, latest))

    def get_assignment_for_recipient(self, event_id: str, recipient_id: str) -> Assignment | None:
        latest = self.latest_assignment_version(event_id)
        return next((a for (stored_event_id, _, version), a in self._assignments.items()
                     if stored_event_id == event_id and version == latest
                     and a.recipient_id == recipient_id), None)

    def list_assignments_internal(self, event_id: str) -> list[Assignment]:
        latest = self.latest_assignment_version(event_id)
        return [a for (stored_event_id, _, version), a in self._assignments.items()
                if stored_event_id == event_id and version == latest]

    def add_audit(self, audit_entry: AuditEntry) -> None:
        self._audit.setdefault(audit_entry.event_id, []).append(audit_entry)

    def list_audit(self, event_id: str) -> list[AuditEntry]:
        return list(self._audit.get(event_id, []))
