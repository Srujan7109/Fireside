from datetime import datetime, timezone

import pytest

from app.core.errors import ConflictError
from app.domain.enums import EventState, ProposalStatus
from app.domain.models import Assignment, AuditEntry, Event, RecoveryProposal
from app.repositories.memory import InMemoryRepository


def make_event() -> Event:
    now = datetime.now(timezone.utc)
    return Event("event", "Party", 50, now, now, now, state=EventState.ASSIGNMENTS_GENERATED)


def make_proposal(event_id: str, proposal_id: str = "proposal") -> RecoveryProposal:
    return RecoveryProposal(proposal_id, event_id, 1, {}, [], [], [], ProposalStatus.PENDING,
                            datetime.now(timezone.utc))


def make_audit(event_id: str) -> AuditEntry:
    return AuditEntry("audit", event_id, "RECOVERY_COMMITTED", datetime.now(timezone.utc))


def test_recovery_commit_stale_version_saves_nothing() -> None:
    repo = InMemoryRepository()
    event = repo.save_event(make_event())
    proposal = repo.save_proposal(make_proposal(event.id))
    candidate = make_event()
    assignments = [Assignment(event.id, "giver", "new-recipient", 2)]

    with pytest.raises(ConflictError):
        repo.commit_recovery(candidate, 0, proposal, assignments, 2, make_audit(event.id))

    assert repo.latest_assignment_version(event.id) == 0
    assert repo.get_proposal(proposal.proposal_id).status == ProposalStatus.PENDING
    assert repo.list_audit(event.id) == []
    assert repo.get_event(event.id).version == 1


def test_recovery_keeps_old_assignments_and_reads_latest_only() -> None:
    repo = InMemoryRepository()
    event = repo.save_event(make_event())
    original = [Assignment(event.id, "giver", "old-recipient", 1)]
    repo.commit_draw(event, event.version, original, make_audit(event.id))
    proposal = repo.save_proposal(make_proposal(event.id))
    candidate = make_event()
    replacement = [Assignment(event.id, "giver", "new-recipient", 2)]

    repo.commit_recovery(candidate, event.version, proposal, replacement, 2, make_audit(event.id))

    assert repo.latest_assignment_version(event.id) == 2
    assert repo.get_assignment_for_giver(event.id, "giver").recipient_id == "new-recipient"
    assert repo.list_assignments_internal(event.id) == replacement
    assert repo._assignments[(event.id, "giver", 1)].recipient_id == "old-recipient"
    assert repo.get_proposal(proposal.proposal_id).status == ProposalStatus.APPROVED
    assert len(repo.list_audit(event.id)) == 2


def test_only_one_pending_proposal_per_event() -> None:
    repo = InMemoryRepository()
    repo.save_proposal(make_proposal("event", "first"))

    with pytest.raises(ConflictError):
        repo.save_proposal(make_proposal("event", "second"))

