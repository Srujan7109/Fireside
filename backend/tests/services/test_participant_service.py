from datetime import datetime, timedelta, timezone

import pytest

from app.core.errors import DuplicateError, ForbiddenError
from app.domain.enums import EventState, ParticipantStatus
from app.domain.models import Event
from app.services.participant_service import ParticipantService
from app.notifications.base import EmailSender
from app.core.security import hash_token


class FailingSender(EmailSender):
    def _send(self, message): raise RuntimeError("offline")


class Repo:
    def __init__(self, event): self.event, self.people = event, {}
    def get_event(self, event_id): return self.event if event_id == self.event.id else None
    def find_participant_by_email(self, event_id, email): return next((p for p in self.people.values() if p.email == email), None)
    def find_participant_by_token_hash(self, token_hash): return next((p for p in self.people.values() if p.invite_token_hash == token_hash), None)
    def get_participant(self, participant_id): return self.people.get(participant_id)
    def list_participants(self, event_id): return [p for p in self.people.values() if p.event_id == event_id]
    def save_participant(self, p): self.people[p.id] = p; return p


def setup():
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    event = Event("e", "Party", 20, now + timedelta(days=1), now + timedelta(days=2), now + timedelta(days=3), state=EventState.REGISTRATION_OPEN, organizer_id="o")
    repo = Repo(event)
    clock = [now]
    return now, repo, ParticipantService(repo, lambda: clock[0]), clock


def test_invite_duplicate_and_expired_token():
    now, repo, service, clock = setup()
    token = service.invite("e", "o", 1, "A", "a@example.com")
    with pytest.raises(DuplicateError): service.invite("e", "o", 1, "A", "a@example.com")
    clock[0] = now + timedelta(days=2)
    with pytest.raises(ForbiddenError): service.claim_seat(token, "user")


def test_registration_and_edit_after_close_rejected():
    _, repo, service, _ = setup()
    token = service.invite("e", "o", 1, "A", "a@example.com")
    participant = repo.find_participant_by_token_hash(hash_token(token))
    repo.event.state = EventState.REGISTRATION_CLOSED
    with pytest.raises(ForbiddenError): service.register("e", participant.id, {"full_name": "A"})
    with pytest.raises(ForbiddenError): service.update_registration("e", participant.id, {"phone": "1"})


def test_registration_succeeds_when_email_fails():
    _, repo, service, _ = setup()
    service.sender = FailingSender()
    token = service.invite("e", "o", 1, "A", "a@example.com")
    participant = repo.find_participant_by_token_hash(hash_token(token))
    assert service.register("e", participant.id, {"full_name": "A"}).status.value == "REGISTERED"
