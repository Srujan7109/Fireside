import hashlib
from datetime import datetime, timezone

from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.core.security import new_id
from app.domain.enums import EventState, GiftStatus, ParticipantStatus, ProposalStatus
from app.domain.models import Assignment, AuditEntry, RecoveryProposal
from app.engine.recovery import propose_recovery
from app.core.config import Settings
from app.notifications.templates import recovery_update


def _send(sender, message, recipient):
    if sender:
        try:
            sender.send(type(message)(recipient, message.subject, message.body_text))
        except Exception:
            pass


class RecoveryService:
    def __init__(self, repo, clock=None, seed=None, sender=None):
        self.repo = repo
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.seed = seed
        self.sender = sender

    def _event(self, event_id, organizer_id):
        event = self.repo.get_event(event_id)
        if event is None:
            raise NotFoundError("Event not found.")
        if event.organizer_id != organizer_id:
            raise ForbiddenError("Organizer does not own this event.")
        return event

    def _audit(self, event_id, action, actor, detail=""):
        self.repo.add_audit(AuditEntry(new_id("audit"), event_id, action,
                                       self.clock(), actor, detail))

    def withdraw_after_draw(self, token):
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        participant = self.repo.find_participant_by_token_hash(token_hash)
        if participant is None:
            raise NotFoundError("Participant not found.")
        event = self.repo.get_event(participant.event_id)
        if event is None:
            raise NotFoundError("Event not found.")
        if event.state not in {EventState.ASSIGNMENTS_GENERATED, EventState.ASSIGNMENTS_REVEALED}:
            raise ValidationError("Event is not in a recoverable state.")
        participant.status = ParticipantStatus.WITHDRAWN
        self.repo.save_participant(participant)
        self._audit(event.id, "participant_withdrawn", participant.id)

        participants = [p for p in self.repo.list_participants(event.id)
                        if p.status != ParticipantStatus.INVITED]
        ids = {p.id for p in participants}
        assignments = {a.giver_id: a.recipient_id
                       for a in self.repo.list_assignments_internal(event.id)
                       if a.version == self.repo.latest_assignment_version(event.id)
                       and a.giver_id in ids}
        withdrawn = [p.id for p in participants if p.status == ParticipantStatus.WITHDRAWN]
        locked = [p.id for p in participants if p.gift_status != GiftStatus.NOT_STARTED]
        result = propose_recovery(ids, self.repo.list_restrictions(event.id), assignments,
                                  withdrawn, locked, self.seed)
        if not result.ok:
            self._audit(event.id, "recovery_infeasible", None, result.error_code or "INFEASIBLE")
            return {"status": "needs_organizer_action", "reason": result.error_code}

        pending = self.repo.get_pending_proposal(event.id)
        if pending is not None:
            pending.status = ProposalStatus.SUPERSEDED
            self.repo.save_proposal(pending)
        proposal = RecoveryProposal(new_id("recovery"), event.id, event.version,
                                    result.new_assignments, result.changed_givers,
                                    result.flagged_locked, withdrawn, ProposalStatus.PENDING,
                                    self.clock())
        self.repo.save_proposal(proposal)
        self._audit(event.id, "recovery_proposed", None, "Recovery proposal created.")
        return {"status": "recovery_pending"}

    def get_proposal_summary(self, event_id, organizer_id):
        self._event(event_id, organizer_id)
        proposal = self.repo.get_pending_proposal(event_id)
        if proposal is None:
            raise NotFoundError("Pending recovery proposal not found.")
        remaining = len(proposal.new_assignments)
        return {"proposal_id": proposal.proposal_id, "status": proposal.status.value,
                "changed_count": len(proposal.changed_givers),
                "flagged_locked_count": len(proposal.flagged_locked),
                "withdrawn_count": len(proposal.withdrawn_ids), "remaining_count": remaining}

    def approve(self, event_id, organizer_id, proposal_id):
        event = self._event(event_id, organizer_id)
        proposal = self.repo.get_proposal(proposal_id)
        if proposal is None or proposal.event_id != event_id:
            raise NotFoundError("Recovery proposal not found.")
        if proposal.status != ProposalStatus.PENDING or proposal.based_on_version != event.version:
            raise ConflictError("Recovery proposal is no longer current.")
        latest = self.repo.latest_assignment_version(event_id)
        new_version = latest + 1
        assignments = [Assignment(event_id, giver, recipient, new_version)
                       for giver, recipient in proposal.new_assignments.items()]
        expected_version = event.version
        event.version += 1
        counts = (f"changed={len(proposal.changed_givers)};"
                  f"flagged_locked={len(proposal.flagged_locked)};"
                  f"withdrawn={len(proposal.withdrawn_ids)}")
        audit = AuditEntry(new_id("audit"), event_id, "recovery_approved",
                           self.clock(), organizer_id, counts)
        try:
            self.repo.commit_recovery(event, expected_version, proposal, assignments,
                                      new_version, audit)
        except ConflictError:
            raise
        result = {"status": "recovered", "version": new_version,
                "affected_givers_count": len(proposal.changed_givers),
                "_notify_givers": list(proposal.changed_givers)}
        app_url = Settings().app_base_url
        for participant_id in result["_notify_givers"]:
            get_participant = getattr(self.repo, "get_participant", None)
            participant = get_participant(participant_id) if get_participant else next(
                (p for p in self.repo.list_participants(event_id) if p.id == participant_id), None)
            if participant:
                _send(self.sender, recovery_update(participant.name, event.name, app_url), participant.email)
        return result

    def reject(self, event_id, organizer_id, proposal_id):
        self._event(event_id, organizer_id)
        proposal = self.repo.get_proposal(proposal_id)
        if proposal is None or proposal.event_id != event_id:
            raise NotFoundError("Recovery proposal not found.")
        if proposal.status != ProposalStatus.PENDING:
            raise ConflictError("Recovery proposal is no longer pending.")
        proposal.status = ProposalStatus.REJECTED
        self.repo.save_proposal(proposal)
        self._audit(event_id, "recovery_rejected", organizer_id)
        return {"status": "rejected"}
