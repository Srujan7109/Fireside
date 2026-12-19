from app.core.errors import ForbiddenError, NotFoundError, ValidationError
from app.domain.enums import EventState, RestrictionSource
from app.domain.models import Restriction


class RestrictionService:
    def __init__(self, repo, now=None):
        self.repo = repo
        self.now = now

    def _open_event(self, event_id):
        event = self.repo.get_event(event_id)
        if event is None:
            raise NotFoundError("Event not found.")
        if event.state != EventState.REGISTRATION_OPEN:
            raise ForbiddenError("Restrictions are closed.")
        return event

    def _add(self, event_id, giver, recipient, mutual, source):
        ids = {p.id for p in self.repo.list_participants(event_id)}
        if giver not in ids or recipient not in ids:
            raise NotFoundError("Unknown participant.")
        if giver == recipient:
            raise ValidationError("Self restrictions are not allowed.")
        self.repo.add_restriction(event_id, Restriction(giver, recipient, mutual, source))

    def add_organizer_restriction(self, event_id, organizer_id, a, b, mutual):
        event = self._open_event(event_id)
        if event.organizer_id != organizer_id:
            raise ForbiddenError("Organizer does not own this event.")
        self._add(event_id, a, b, mutual, RestrictionSource.ORGANIZER)

    def add_participant_restriction(self, event_id, participant_id, blocked_participant_id):
        participant = self.repo.get_participant(participant_id)
        if participant is None or participant.event_id != event_id:
            raise ForbiddenError("You do not have a seat in this event.")
        if participant.status.value == "WITHDRAWN":
            raise ForbiddenError("Withdrawn participants cannot access this resource.")
        self._open_event(event_id)
        self._add(event_id, participant.id, blocked_participant_id, False,
                  RestrictionSource.PARTICIPANT)
