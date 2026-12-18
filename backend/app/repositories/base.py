from abc import ABC, abstractmethod

from app.domain.enums import EventState
from app.domain.models import Assignment, AuditEntry, Event, Participant, Restriction


class Repository(ABC):
    @abstractmethod
    def save_event(self, event: Event, expected_version: int | None = None) -> Event: ...

    @abstractmethod
    def get_event(self, event_id: str) -> Event | None: ...

    @abstractmethod
    def list_events_by_organizer(self, organizer_id: str) -> list[Event]: ...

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
    def get_assignment_for_giver(self, event_id: str, giver_id: str) -> Assignment | None: ...

    @abstractmethod
    def list_assignments_internal(self, event_id: str) -> list[Assignment]: ...

    @abstractmethod
    def add_audit(self, audit_entry: AuditEntry) -> None: ...

    @abstractmethod
    def list_audit(self, event_id: str) -> list[AuditEntry]: ...
