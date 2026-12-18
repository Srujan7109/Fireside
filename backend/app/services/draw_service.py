import hashlib
from datetime import datetime, timezone

from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.core.security import new_id
from app.domain.enums import EventState, ParticipantStatus
from app.domain.models import Assignment, AuditEntry
from app.domain.state_machine import transition
from app.engine.api import generate_assignments
from app.core.config import Settings
from app.notifications.templates import assignments_ready


def _send(sender, message, recipient):
    if sender:
        try:
            sender.send(type(message)(recipient, message.subject, message.body_text))
        except Exception:
            pass


class DrawService:
    def __init__(self, repo, clock=None, rng_seed=None, sender=None):
        self.repo = repo
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.rng_seed = rng_seed
        self.sender = sender

    def _event(self, event_id, organizer_id):
        event = self.repo.get_event(event_id)
        if event is None:
            raise NotFoundError("Event not found.")
        if event.organizer_id != organizer_id:
            raise ForbiddenError("Organizer does not own this event.")
        return event

    def generate(self, event_id, organizer_id, idempotency_key):
        event = self._event(event_id, organizer_id)
        if event.draw_key == idempotency_key and event.state in {
            EventState.ASSIGNMENTS_GENERATED, EventState.ASSIGNMENTS_REVEALED, EventState.COMPLETED
        }:
            return {"status": "generated", "count": len(self.repo.list_assignments_internal(event_id))}
        if event.state != EventState.READY_FOR_DRAW:
            error = ValidationError("Event is not ready for the draw.")
            error.error_code = "INVALID_STATE"
            raise error

        participants = [p for p in self.repo.list_participants(event_id)
                        if p.status == ParticipantStatus.REGISTERED]
        participant_ids = {p.id for p in participants}
        restrictions = [
            (r.giver_id, r.recipient_id, r.mutual)
            for r in self.repo.list_restrictions(event_id)
            if r.giver_id in participant_ids and r.recipient_id in participant_ids
        ]
        result = generate_assignments((p.id for p in participants), restrictions, seed=self.rng_seed)
        if not result.ok:
            error = ValidationError(result.explanation or "Unable to generate assignments.")
            error.error_code = result.error_code
            raise error

        expected_version = event.version
        transition(event, EventState.ASSIGNMENTS_GENERATED)
        event.draw_key = idempotency_key
        assignments = [Assignment(event_id, giver, recipient, 1)
                       for giver, recipient in result.assignments.items()]
        audit = AuditEntry(new_id("audit"), event_id, "ASSIGNMENTS_GENERATED", self.clock(),
                           organizer_id, "Assignments generated.")
        try:
            self.repo.commit_draw(event, expected_version, assignments, audit)
        except ConflictError:
            winner = self.repo.get_event(event_id)
            if winner and winner.draw_key == idempotency_key:
                return {"status": "generated", "count": len(self.repo.list_assignments_internal(event_id))}
            raise
        return {"status": "generated", "count": len(assignments)}

    def reveal(self, event_id, organizer_id):
        event = self._event(event_id, organizer_id)
        expected_version = event.version
        transition(event, EventState.ASSIGNMENTS_REVEALED)
        self.repo.save_event(event, expected_version=expected_version)
        self.repo.add_audit(AuditEntry(new_id("audit"), event_id, "ASSIGNMENTS_REVEALED",
                                       self.clock(), organizer_id, "Assignments revealed."))
        app_url = Settings().app_base_url
        for participant in self.repo.list_participants(event_id):
            if participant.status == ParticipantStatus.REGISTERED:
                _send(self.sender, assignments_ready(participant.name, event.name, app_url), participant.email)
        return event

    def get_my_assignment(self, token):
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        participant = self.repo.find_participant_by_token_hash(token_hash)
        if participant is None:
            raise NotFoundError("Participant not found.")
        if participant.status == ParticipantStatus.WITHDRAWN:
            raise ForbiddenError("Withdrawn participants cannot view assignments.")
        event = self.repo.get_event(participant.event_id)
        if event is None:
            raise NotFoundError("Event not found.")
        if event.state not in {EventState.ASSIGNMENTS_REVEALED, EventState.COMPLETED}:
            raise ForbiddenError("Assignments have not been revealed.")
        assignment = self.repo.get_assignment_for_giver(event.id, participant.id)
        if assignment is None:
            raise NotFoundError("Assignment not found.")
        recipient = self.repo.get_participant(assignment.recipient_id)
        if recipient is None:
            raise NotFoundError("Assignment recipient not found.")
        wishlist = getattr(recipient, "wishlist", None)
        address = getattr(recipient, "address", None)
        return {"recipient": {"full_name": recipient.name,
                              "wishlist": wishlist.items if wishlist else [],
                              "address": address},
                "budget": event.budget, "currency": event.currency,
                "dispatch_deadline": event.dispatch_deadline}
