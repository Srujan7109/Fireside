from datetime import datetime, timezone

import pytest

from app.core.errors import ConflictError
from app.domain.enums import EventState
from app.domain.models import Assignment, AuditEntry, Event, Participant
from app.repositories.memory import InMemoryRepository


def make_event() -> Event:
    now = datetime.now(timezone.utc)
    return Event("event-1", "Holiday", 50, now, now, now, organizer_id="organizer-1")


def test_save_event_checks_version_and_bumps_version() -> None:
    repository = InMemoryRepository()
    event = make_event()
    repository.save_event(event)
    assert event.version == 1
    repository.save_event(event, expected_version=1)
    assert event.version == 2
    with pytest.raises(ConflictError):
        repository.save_event(event, expected_version=1)


def test_commit_draw_stale_version_saves_nothing() -> None:
    repository = InMemoryRepository()
    stored_event = make_event()
    repository.save_event(stored_event)
    candidate = make_event()
    candidate.state = EventState.ASSIGNMENTS_GENERATED
    assignment = Assignment("event-1", "giver", "recipient", 2)
    audit = AuditEntry("audit-1", "event-1", "DRAW", datetime.now(timezone.utc), detail="draw complete")

    with pytest.raises(ConflictError):
        repository.commit_draw(candidate, expected_version=0, assignments=[assignment], audit_entry=audit)

    assert repository.get_event("event-1") is stored_event
    assert repository.get_assignment_for_giver("event-1", "giver") is None
    assert repository.list_audit("event-1") == []


def test_participant_lookup_by_email_and_token_hash() -> None:
    repository = InMemoryRepository()
    participant = Participant("p1", "event-1", "Sam", "Sam@Example.com", invite_token_hash="hashed")
    repository.save_participant(participant)

    assert repository.find_participant_by_email("event-1", "sam@example.com") is participant
    assert repository.find_participant_by_email("another-event", "sam@example.com") is None
    assert repository.find_participant_by_token_hash("hashed") is participant
    assert repository.find_participant_by_token_hash("raw-token") is None
