from datetime import datetime, timedelta, timezone

import pytest

from app.core.errors import ForbiddenError, InvalidTransitionError
from app.domain.enums import EventState, ParticipantStatus
from app.domain.models import Participant
from app.repositories.memory import InMemoryRepository
from app.services.event_service import EventService


class Repo:
    def __init__(self):
        self.events, self.people, self.audit = {}, {}, []
    def save_event(self, event, expected_version=None): self.events[event.id] = event; return event
    def get_event(self, event_id): return self.events.get(event_id)
    def list_events_in_state(self, state): return [e for e in self.events.values() if e.state == state]
    def list_participants(self, event_id): return [p for p in self.people.values() if p.event_id == event_id]
    def list_restrictions(self, event_id): return []
    def add_audit(self, entry): self.audit.append(entry)


def setup():
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    repo = Repo()
    service = EventService(repo, lambda: now)
    event = service.create_event("owner", "Party", 20, now + timedelta(days=1), now + timedelta(days=2), now + timedelta(days=3))
    return now, repo, service, event


def test_wrong_organizer_and_bad_transition():
    _, _, service, event = setup()
    with pytest.raises(ForbiddenError): service.open_registration(event.id, "wrong")
    with pytest.raises(InvalidTransitionError): service.close_registration(event.id, "owner")


def test_deadline_auto_close_and_validation_failure():
    now, repo, service, event = setup()
    event = service.open_registration(event.id, "owner")
    service.now = lambda: event.registration_deadline + timedelta(seconds=1)
    assert service.close_due_events() == 1
    assert service.run_validation(event.id, "owner") == ["At least 3 participants are required."]
    assert repo.get_event(event.id).state == EventState.VALIDATION


def test_registration_summary_counts():
    _, repo, service, event = setup()
    repo.people["p"] = Participant("p", event.id, "P", "p@example.com", ParticipantStatus.INVITED)
    assert service.get_registration_summary(event.id, "owner")["incomplete"] == 1


def test_valid_event_reaches_ready_for_draw():
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    repo = InMemoryRepository()
    service = EventService(repo, lambda: now)
    event = service.create_event("owner", "Party", 20, now + timedelta(days=1), now + timedelta(days=2), now + timedelta(days=3))
    repo.save_event(event)
    service.open_registration(event.id, "owner")
    for seat_index, participant_id in enumerate(("p1", "p2", "p3"), start=1):
        repo.save_participant(Participant(participant_id, event.id, participant_id, f"{participant_id}@example.com", ParticipantStatus.REGISTERED, seat_index=seat_index))
    service.close_registration(event.id, "owner")

    assert service.run_validation(event.id, "owner") == []
    assert repo.get_event(event.id).state == EventState.READY_FOR_DRAW
