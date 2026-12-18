from datetime import datetime, timedelta, timezone

import pytest

from app.core.errors import DuplicateError, ForbiddenError
from app.domain.enums import EventState
from app.domain.models import Event
from app.services.participant_service import ParticipantService


class Repo:
    def __init__(self, event): self.event, self.people = event, {}
    def get_event(self, event_id): return self.event if event_id == self.event.id else None
    def find_participant_by_email(self, event_id, email): return next((p for p in self.people.values() if p.email == email), None)
    def find_participant_by_token_hash(self, token_hash): return next((p for p in self.people.values() if p.invite_token_hash == token_hash), None)
    def save_participant(self, p): self.people[p.id] = p; return p


def setup():
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    event = Event("e", "Party", 20, now + timedelta(days=1), now + timedelta(days=2), now + timedelta(days=3), state=EventState.REGISTRATION_OPEN, organizer_id="o")
    repo = Repo(event)
    clock = [now]
    return now, repo, ParticipantService(repo, lambda: clock[0]), clock


def test_invite_duplicate_and_expired_token():
    now, repo, service, clock = setup()
    token = service.invite("e", "o", "A", "a@example.com")
    with pytest.raises(DuplicateError): service.invite("e", "o", "A", "a@example.com")
    clock[0] = now + timedelta(days=2)
    with pytest.raises(ForbiddenError): service.register(token, {"full_name": "A"})


def test_edit_after_close_rejected():
    _, repo, service, _ = setup()
    token = service.invite("e", "o", "A", "a@example.com")
    repo.event.state = EventState.REGISTRATION_CLOSED
    with pytest.raises(ForbiddenError): service.update_registration(token, {"phone": "1"})
