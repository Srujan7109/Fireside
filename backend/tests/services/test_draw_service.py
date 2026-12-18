from copy import deepcopy
from datetime import datetime, timezone
from threading import Barrier, Thread

import pytest

from app.core.errors import ConflictError, ForbiddenError, ValidationError
from app.domain.enums import EventState, ParticipantStatus, RestrictionSource
from app.domain.models import Event, Participant, Restriction
from app.services.draw_service import DrawService
from app.notifications.base import EmailSender


class Sender(EmailSender):
    def __init__(self, fail=False): self.messages, self.fail = [], fail
    def _send(self, message):
        if self.fail: raise RuntimeError("offline")
        self.messages.append(message); return True


class MemoryRepo:
    def __init__(self, participants, restrictions=()):
        self.event = Event("e", "Party", 25, datetime.now(timezone.utc),
                           datetime.now(timezone.utc), datetime.now(timezone.utc),
                           state=EventState.READY_FOR_DRAW, organizer_id="owner")
        self.participants = {p.id: p for p in participants}
        self.restrictions = list(restrictions)
        self.assignments = []
        self.audit = []
        self.lock = __import__("threading").Lock()

    def get_event(self, event_id):
        return deepcopy(self.event) if event_id == "e" else None

    def list_participants(self, event_id):
        return list(self.participants.values())

    def list_restrictions(self, event_id):
        return self.restrictions

    def commit_draw(self, event, expected_version, assignments, audit_entry):
        with self.lock:
            if self.event.version != expected_version:
                raise ConflictError("Version conflict")
            self.event = deepcopy(event)
            self.assignments.extend(assignments)
            self.audit.append(audit_entry)

    def list_assignments_internal(self, event_id):
        return list(self.assignments)

    def save_event(self, event, expected_version=None):
        self.event = deepcopy(event)

    def add_audit(self, entry):
        self.audit.append(entry)

    def find_participant_by_token_hash(self, token_hash):
        import hashlib
        return next((p for p in self.participants.values()
                     if p.invite_token_hash == token_hash), None)

    def get_assignment_for_giver(self, event_id, giver_id):
        return next((a for a in self.assignments if a.giver_id == giver_id), None)

    def get_participant(self, participant_id):
        return self.participants.get(participant_id)


def people(count=6):
    return [Participant(str(i), "e", f"Person {i}", f"{i}@example.com",
                        status=ParticipantStatus.REGISTERED) for i in range(count)]


def test_generate_is_private_and_audits_no_pairings():
    repo = MemoryRepo(people(), [Restriction("0", "1", False, RestrictionSource.ORGANIZER)])
    result = DrawService(repo, rng_seed=7).generate("e", "owner", "key")
    assert result == {"status": "generated", "count": 6}
    assert "recipient" not in result and "recipient_id" not in result
    assert len(repo.assignments) == 6
    assert all(a.recipient_id not in entry.detail for entry in repo.audit for a in repo.assignments)


def test_same_key_is_idempotent_and_new_key_conflicts():
    repo = MemoryRepo(people())
    service = DrawService(repo, rng_seed=3)
    service.generate("e", "owner", "key")
    service.generate("e", "owner", "key")
    assert len(repo.assignments) == 6
    with pytest.raises(ValidationError):
        service.generate("e", "owner", "other")


def test_infeasible_draw_leaves_state_and_storage_unchanged():
    ps = people(2)
    restrictions = [Restriction("0", "1", False, RestrictionSource.ORGANIZER),
                    Restriction("1", "0", False, RestrictionSource.ORGANIZER)]
    repo = MemoryRepo(ps, restrictions)
    before = repo.get_event("e")
    with pytest.raises(ValidationError):
        DrawService(repo).generate("e", "owner", "key")
    assert repo.get_event("e") == before
    assert repo.assignments == [] and repo.audit == []


def test_concurrent_same_key_commits_once():
    repo = MemoryRepo(people())
    service = DrawService(repo, rng_seed=4)
    barrier = Barrier(2)
    errors = []
    def run():
        try:
            barrier.wait()
            service.generate("e", "owner", "key")
        except Exception as exc:
            errors.append(exc)
    threads = [Thread(target=run) for _ in range(2)]
    for thread in threads: thread.start()
    for thread in threads: thread.join()
    assert errors == []
    assert len(repo.assignments) == 6


def test_wrong_organizer_and_assignment_before_reveal_are_forbidden():
    repo = MemoryRepo(people())
    service = DrawService(repo)
    with pytest.raises(ForbiddenError):
        service.generate("e", "intruder", "key")
    repo.participants["0"].invite_token_hash = __import__("hashlib").sha256(b"token").hexdigest()
    with pytest.raises(ForbiddenError):
        service.get_my_assignment("token")


def test_revealed_assignment_is_only_givers_own_row():
    repo = MemoryRepo(people())
    service = DrawService(repo, rng_seed=8)
    service.generate("e", "owner", "key")
    service.reveal("e", "owner")
    import hashlib
    repo.participants["0"].invite_token_hash = hashlib.sha256(b"token").hexdigest()
    response = service.get_my_assignment("token")
    assert "recipient" in response
    assert response["recipient"]["full_name"] == repo.participants[
        next(a.recipient_id for a in repo.assignments if a.giver_id == "0")].name


def test_reveal_emails_each_registered_person_without_recipient_data():
    repo, sender = MemoryRepo(people(4)), Sender()
    service = DrawService(repo, rng_seed=8, sender=sender)
    service.generate("e", "owner", "key")
    service.reveal("e", "owner")
    assert len(sender.messages) == 4
    assert {message.to for message in sender.messages} == {p.email for p in repo.participants.values()}
    assert all("recipient" not in message.body_text.lower() and "@example.com" not in message.body_text for message in sender.messages)


def test_draw_and_reveal_succeed_when_email_fails():
    repo = MemoryRepo(people(3))
    service = DrawService(repo, rng_seed=4, sender=Sender(fail=True))
    assert service.generate("e", "owner", "key")["count"] == 3
    service.reveal("e", "owner")

