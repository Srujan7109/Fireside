from datetime import datetime, timedelta, timezone

import pytest

from app.core.errors import ForbiddenError
from app.core.security import hash_token
from app.domain.enums import EventState
from app.domain.models import Event, Participant
from app.services.restriction_service import RestrictionService


class Repo:
    def __init__(self, event, people): self.event, self.people, self.restrictions = event, people, []
    def get_event(self, event_id): return self.event
    def get_participant(self, participant_id): return next((p for p in self.people if p.id == participant_id), None)
    def list_participants(self, event_id): return self.people
    def find_participant_by_token_hash(self, token_hash): return next((p for p in self.people if p.invite_token_hash == token_hash), None)
    def add_restriction(self, event_id, restriction): self.restrictions.append(restriction)


def test_participant_restriction_is_only_own_giving():
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    event = Event("e", "Party", 20, now + timedelta(days=1), now + timedelta(days=2), now + timedelta(days=3), state=EventState.REGISTRATION_OPEN)
    people = [Participant("a", "e", "A", "a", invite_token_hash=hash_token("ta")), Participant("b", "e", "B", "b", invite_token_hash=hash_token("tb")), Participant("c", "e", "C", "c")]
    repo = Repo(event, people)
    service = RestrictionService(repo)
    service.add_participant_restriction("e", "a", "b")
    assert repo.restrictions[0].giver_id == "a"
    assert repo.restrictions[0].mutual is False
    service.add_participant_restriction("e", "b", "c")
    assert repo.restrictions[1].giver_id == "b"
    assert repo.restrictions[1].giver_id != "a"
