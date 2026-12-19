from abc import ABC, abstractmethod

from app.domain.enums import EventState
from app.domain.models import Assignment, AuditEntry, Event, Participant, RecoveryProposal, Restriction, User, OtpChallenge, Session


class Repository(ABC):
    @abstractmethod
    def save_user(self, user: User) -> User: ...

    @abstractmethod
    def get_user(self, user_id: str) -> User | None: ...

    @abstractmethod
    def find_user_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    def find_user_by_phone(self, phone: str) -> User | None: ...

    @abstractmethod
    def save_otp(self, otp: OtpChallenge) -> OtpChallenge: ...

    @abstractmethod
    def get_otp(self, email: str) -> OtpChallenge | None: ...

    @abstractmethod
    def delete_otp(self, email: str) -> None: ...

    @abstractmethod
    def save_session(self, session: Session) -> Session: ...

    @abstractmethod
    def get_session_by_hash(self, token_hash: str) -> Session | None: ...

    @abstractmethod
    def delete_session(self, token_hash: str) -> None: ...

    @abstractmethod
    def save_event(self, event: Event, expected_version: int | None = None) -> Event: ...

    @abstractmethod
    def get_event(self, event_id: str) -> Event | None: ...

    @abstractmethod
    def list_events_by_organizer(self, organizer_id: str) -> list[Event]: ...

    @abstractmethod
    def list_events_for_user(self, user_id: str) -> list[tuple[Event, str]]: ...

    @abstractmethod
    def find_participant_by_user(self, event_id: str, user_id: str) -> Participant | None: ...

    @abstractmethod
    def list_events_in_state(self, state: EventState) -> list[Event]: ...

    @abstractmethod
    def save_participant(self, participant: Participant) -> Participant: ...

    @abstractmethod
    def get_participant(self, participant_id: str) -> Participant | None: ...

    @abstractmethod
    def list_participants(self, event_id: str) -> list[Participant]: ...

    @abstractmethod
    def find_participant_by_email(self, event_id: str, email: str) -> Participant | None: ...

    @abstractmethod
    def find_participant_by_token_hash(self, hash: str) -> Participant | None: ...

    @abstractmethod
    def get_assignment_for_recipient(self, event_id: str, recipient_id: str) -> Assignment | None: ...

    @abstractmethod
    def add_restriction(self, event_id: str, restriction: Restriction) -> None: ...

    @abstractmethod
    def list_restrictions(self, event_id: str) -> list[Restriction]: ...

    @abstractmethod
    def remove_restriction(self, event_id: str, giver_id: str, recipient_id: str) -> None: ...

    @abstractmethod
    def commit_draw(
        self,
        event: Event,
        expected_version: int,
        assignments: list[Assignment],
        audit_entry: AuditEntry,
    ) -> None: ...

    @abstractmethod
    def save_proposal(self, proposal: RecoveryProposal) -> RecoveryProposal: ...

    @abstractmethod
    def get_proposal(self, proposal_id: str) -> RecoveryProposal | None: ...

    @abstractmethod
    def get_pending_proposal(self, event_id: str) -> RecoveryProposal | None: ...

    @abstractmethod
    def latest_assignment_version(self, event_id: str) -> int: ...

    @abstractmethod
    def commit_recovery(
        self, event: Event, expected_version: int, proposal: RecoveryProposal,
        new_assignments: list[Assignment], new_version: int, audit_entry: AuditEntry,
    ) -> None: ...

    @abstractmethod
    def get_assignment_for_giver(self, event_id: str, giver_id: str) -> Assignment | None: ...

    @abstractmethod
    def list_assignments_internal(self, event_id: str) -> list[Assignment]: ...

    @abstractmethod
    def add_audit(self, audit_entry: AuditEntry) -> None: ...

    @abstractmethod
    def list_audit(self, event_id: str) -> list[AuditEntry]: ...
