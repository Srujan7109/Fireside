from datetime import datetime, timezone
from copy import deepcopy

from app.core.errors import ForbiddenError, NotFoundError, ValidationError
from app.core.security import new_id
from app.domain.enums import EventState, ParticipantStatus
from app.domain.models import AuditEntry, Event
from app.domain.state_machine import transition
from app.engine.validation import validate_input


class EventService:
    def __init__(self, repo, now=None):
        self.repo = repo
        self.now = now or (lambda: datetime.now(timezone.utc))

    def _event(self, event_id, organizer_id):
        event = self.repo.get_event(event_id)
        if event is None:
            raise NotFoundError("Event not found.")
        if event.organizer_id != organizer_id:
            raise ForbiddenError("Organizer does not own this event.")
        return event

    def _audit(self, event, action, actor=None, detail=""):
        self.repo.add_audit(AuditEntry(new_id("audit"), event.id, action, self.now(), actor, detail))

    def _change(self, event, target, actor=None):
        event = deepcopy(event)
        expected = event.version
        transition(event, target)
        event = self.repo.save_event(event, expected_version=expected)
        self._audit(event, target.value, actor)
        return event

    def create_event(self, organizer_id, name, budget, registration_deadline, dispatch_deadline, exchange_date, seat_count=6, theme="couch"):
        now = self.now()
        if budget <= 0:
            raise ValidationError("Budget must be greater than zero.")
        if not 4 <= seat_count <= 12 or theme not in {"couch", "table", "fireplace"}:
            raise ValidationError("Seat count or theme is invalid.")
        if not (registration_deadline < dispatch_deadline < exchange_date) or registration_deadline <= now:
            raise ValidationError("Deadlines must be future and ordered registration < dispatch < exchange.")
        event = Event(new_id("event"), name, budget, registration_deadline, dispatch_deadline,
                      exchange_date, organizer_id=organizer_id, seat_count=seat_count, theme=theme)
        self.repo.save_event(event, expected_version=None)
        self._audit(event, "EVENT_CREATED", organizer_id)
        return event

    def set_seat_count(self, event_id, organizer_id, n):
        event = self._event(event_id, organizer_id)
        if event.state not in {EventState.CREATED, EventState.REGISTRATION_OPEN}:
            raise ForbiddenError("Seat count cannot change after registration opens.")
        occupied = len(self.repo.list_participants(event_id))
        if (not 4 <= n <= 12 or n < occupied or
                any(p.seat_index > n for p in self.repo.list_participants(event_id))):
            raise ValidationError("Seat count must be 4-12 and at least the occupied seat count.")
        event.seat_count = n
        return self.repo.save_event(event, expected_version=event.version)

    def open_registration(self, event_id, organizer_id):
        event = self._event(event_id, organizer_id)
        event = self._change(event, EventState.REGISTRATION_OPEN, organizer_id)
        return event

    def close_registration(self, event_id, organizer_id):
        event = self._event(event_id, organizer_id)
        event = self._change(event, EventState.REGISTRATION_CLOSED, organizer_id)
        return event

    def close_due_events(self):
        events = self.repo.list_events_in_state(EventState.REGISTRATION_OPEN)
        count = 0
        for event in events:
            if event.registration_deadline <= self.now():
                event = self._change(event, EventState.REGISTRATION_CLOSED)
                count += 1
        return count

    def run_validation(self, event_id, organizer_id):
        event = self._event(event_id, organizer_id)
        event = self._change(event, EventState.VALIDATION, organizer_id)
        participants = [p for p in self.repo.list_participants(event_id) if p.status == ParticipantStatus.REGISTERED]
        restrictions = self.repo.list_restrictions(event_id)
        errors = validate_input((p.id for p in participants),
                                ((r.giver_id, r.recipient_id) for r in restrictions))
        if not errors:
            event = self._change(event, EventState.READY_FOR_DRAW, organizer_id)
        return errors

    def cancel_event(self, event_id, organizer_id):
        event = self._event(event_id, organizer_id)
        event = self._change(event, EventState.CANCELLED, organizer_id)
        return event

    def get_registration_summary(self, event_id, organizer_id):
        self._event(event_id, organizer_id)
        participants = self.repo.list_participants(event_id)
        return {"invited": sum(p.status == ParticipantStatus.INVITED for p in participants),
                "registered": sum(p.status == ParticipantStatus.REGISTERED for p in participants),
                "incomplete": sum(p.status == ParticipantStatus.INVITED for p in participants),
                "withdrawn": sum(p.status == ParticipantStatus.WITHDRAWN for p in participants)}
