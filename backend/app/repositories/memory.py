from threading import Lock

from app.core.errors import ConflictError, DuplicateError
from app.domain.enums import EventState
from app.domain.models import Assignment, AuditEntry, Event, Participant, Restriction
from app.repositories.base import Repository


class InMemoryRepository(Repository):
    def __init__(self) -> None:
        self._events: dict[str, Event] = {}
        self._participants: dict[str, Participant] = {}
        self._restrictions: dict[str, list[Restriction]] = {}
        self._assignments: dict[tuple[str, str], Assignment] = {}
        self._audit: dict[str, list[AuditEntry]] = {}
        self._lock = Lock()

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

    def list_events_in_state(self, state: EventState) -> list[Event]:
        return [event for event in self._events.values() if event.state == state]

    def save_participant(self, participant: Participant) -> Participant:
        with self._lock:
            if participant.id in self._participants:
                raise DuplicateError("Participant already exists")
            self._participants[participant.id] = participant
            return participant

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
            keys = [(a.event_id, a.giver_id) for a in assignments]
            if len(set(keys)) != len(keys) or any(key in self._assignments for key in keys):
                raise DuplicateError("Assignment already exists")
            event.version = expected_version + 1
            self._events[event.id] = event
            for assignment in assignments:
                self._assignments[(assignment.event_id, assignment.giver_id)] = assignment
            self._audit.setdefault(audit_entry.event_id, []).append(audit_entry)

    def get_assignment_for_giver(self, event_id: str, giver_id: str) -> Assignment | None:
        return self._assignments.get((event_id, giver_id))

    def list_assignments_internal(self, event_id: str) -> list[Assignment]:
        return [a for (stored_event_id, _), a in self._assignments.items() if stored_event_id == event_id]

    def add_audit(self, audit_entry: AuditEntry) -> None:
        self._audit.setdefault(audit_entry.event_id, []).append(audit_entry)

    def list_audit(self, event_id: str) -> list[AuditEntry]:
        return list(self._audit.get(event_id, []))
