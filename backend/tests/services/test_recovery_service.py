from datetime import datetime, timezone
import hashlib
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.core.errors import ConflictError, ForbiddenError
from app.domain.enums import EventState, GiftStatus, ParticipantStatus, ProposalStatus
from app.domain.models import Assignment, Event, Participant
from app.services.recovery_service import RecoveryService
from app.services.draw_service import DrawService


class Repo:
    def __init__(self):
        self.event = Event("e", "party", 20, datetime.now(timezone.utc), datetime.now(timezone.utc),
                           datetime.now(timezone.utc), state=EventState.ASSIGNMENTS_REVEALED,
                           version=3, organizer_id="o")
        self.people = [Participant(str(i), "e", str(i), str(i), ParticipantStatus.REGISTERED,
                                   invite_token_hash=hashlib.sha256(str(i).encode()).hexdigest())
                       for i in range(6)]
        self.assignments = [Assignment("e", str(i), str((i + 1) % 6), 1) for i in range(6)]
        self.proposals, self.audits = {}, []

    def get_event(self, event_id): return self.event if event_id == "e" else None
    def find_participant_by_token_hash(self, value):
        return next((p for p in self.people if p.invite_token_hash == value), None)
    def save_participant(self, participant): return participant
    def list_participants(self, event_id): return self.people
    def list_assignments_internal(self, event_id): return self.assignments
    def latest_assignment_version(self, event_id): return max(a.version for a in self.assignments)
    def list_restrictions(self, event_id): return []
    def get_pending_proposal(self, event_id):
        return next((p for p in self.proposals.values() if p.status == ProposalStatus.PENDING), None)
    def save_proposal(self, proposal): self.proposals[proposal.proposal_id] = proposal; return proposal
    def get_proposal(self, proposal_id): return self.proposals.get(proposal_id)
    def add_audit(self, audit): self.audits.append(audit)
    def commit_recovery(self, event, expected_version, proposal, assignments, new_version, audit):
        if self.event.version not in {expected_version, expected_version + 1} or proposal.status != ProposalStatus.PENDING:
            raise ConflictError("race")
        self.event.version = event.version
        proposal.status = ProposalStatus.APPROVED
        self.assignments = assignments
        self.audits.append(audit)


def service(repo):
    return RecoveryService(repo, clock=lambda: datetime.now(timezone.utc), seed=4)


def withdraw(repo, participant="0"):
    return service(repo).withdraw_after_draw(participant)


def test_withdraw_propose_approve_preserves_valid_assignment_cycle():
    repo = Repo()
    assert withdraw(repo) == {"status": "recovery_pending"}
    proposal = repo.get_pending_proposal("e")
    result = service(repo).approve("e", "o", proposal.proposal_id)
    assert result["status"] == "recovered"
    assert len(repo.assignments) == 5
    assert all(a.giver_id != a.recipient_id for a in repo.assignments)
    assert "0" not in {a.recipient_id for a in repo.assignments}
    assert sum(a.version == 2 for a in repo.assignments) == 5


def test_summary_is_organizer_blind_and_wrong_organizer_is_forbidden():
    repo = Repo(); withdraw(repo)
    summary = service(repo).get_proposal_summary("e", "o")
    assert set(summary) == {"proposal_id", "status", "changed_count", "flagged_locked_count",
                            "withdrawn_count", "remaining_count"}
    assert set(summary) == {"proposal_id", "status", "changed_count", "flagged_locked_count",
                            "withdrawn_count", "remaining_count"}
    with pytest.raises(ForbiddenError): service(repo).get_proposal_summary("e", "bad")


def test_second_withdrawal_supersedes_proposal_and_includes_both():
    repo = Repo(); withdraw(repo, "0"); first = repo.get_pending_proposal("e")
    withdraw(repo, "1")
    assert first.status == ProposalStatus.SUPERSEDED
    assert repo.get_pending_proposal("e").withdrawn_ids == ["0", "1"]


def test_stale_proposal_conflicts_and_locked_count_is_reported():
    repo = Repo(); repo.people[2].gift_status = GiftStatus.PURCHASED
    repo.assignments[2].recipient_id = "0"
    withdraw(repo)
    proposal = repo.get_pending_proposal("e")
    assert len(proposal.flagged_locked) == 1
    repo.event.version += 1
    with pytest.raises(ConflictError): service(repo).approve("e", "o", proposal.proposal_id)


def test_infeasible_result_does_not_create_proposal_or_change_assignments(monkeypatch):
    from app.services import recovery_service
    repo = Repo(); before = list(repo.assignments)
    monkeypatch.setattr(recovery_service, "propose_recovery", lambda *args: type("R", (), {
        "ok": False, "error_code": "INFEASIBLE"})())
    assert withdraw(repo)["status"] == "needs_organizer_action"
    assert repo.assignments == before and not repo.proposals
    assert repo.audits[-1].action == "recovery_infeasible"
    assert "0" not in repo.audits[-1].detail


def test_withdraw_before_reveal_can_be_approved_and_audit_has_no_pairings():
    repo = Repo(); repo.event.state = EventState.ASSIGNMENTS_GENERATED
    withdraw(repo)
    proposal = repo.get_pending_proposal("e")
    assert service(repo).approve("e", "o", proposal.proposal_id)["status"] == "recovered"
    assert all("->" not in audit.detail for audit in repo.audits)
    assert all(a.action != "recovery_approved" or "recipient" not in a.detail for a in repo.audits)


def test_two_threads_approving_same_proposal_only_one_succeeds():
    repo = Repo(); withdraw(repo)
    proposal = repo.get_pending_proposal("e")
    def approve():
        try:
            service(repo).approve("e", "o", proposal.proposal_id)
            return "ok"
        except ConflictError:
            return "conflict"
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: approve(), range(2)))
    assert outcomes.count("ok") == 1
    assert outcomes.count("conflict") == 1


def test_withdrawn_participant_cannot_fetch_assignment():
    repo = Repo(); withdraw(repo)
    with pytest.raises(ForbiddenError):
        DrawService(repo).get_my_assignment("0")
