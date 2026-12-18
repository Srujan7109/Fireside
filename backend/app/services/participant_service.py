from datetime import datetime, timezone

from app.core.errors import DuplicateError, ForbiddenError, NotFoundError
from app.core.security import generate_invite_token, hash_token, new_id
from app.domain.enums import EventState, ParticipantStatus
from app.domain.models import Participant
from app.core.config import Settings
from app.notifications.templates import invite as invite_email, registration_confirmed, withdrawal_ack


def _send(sender, message, recipient):
    if sender:
        try:
            message = type(message)(recipient, message.subject, message.body_text)
            sender.send(message)
        except Exception:
            pass


class ParticipantService:
    def __init__(self, repo, now=None, sender=None):
        self.repo = repo
        self.now = now or (lambda: datetime.now(timezone.utc))
        self.sender = sender

    def _event(self, event_id, organizer_id):
        event = self.repo.get_event(event_id)
        if event is None:
            raise NotFoundError("Event not found.")
        if event.organizer_id != organizer_id:
            raise ForbiddenError("Organizer does not own this event.")
        if event.state != EventState.REGISTRATION_OPEN:
            raise ForbiddenError("Registration is not open.")
        return event

    def invite(self, event_id, organizer_id, name, email):
        event = self._event(event_id, organizer_id)
        if self.repo.find_participant_by_email(event_id, email):
            raise DuplicateError("Email already invited to this event.")
        token = generate_invite_token()
        participant = Participant(new_id("participant"), event_id, name, email,
                                  invite_token_hash=hash_token(token), invite_expires_at=event.registration_deadline)
        self.repo.save_participant(participant)
        url = Settings().app_base_url.rstrip("/") + "/join?token=" + token
        _send(self.sender, invite_email(name, event.name, event.budget, event.currency,
                                       event.registration_deadline.isoformat(), url), email)
        return token

    def _participant(self, token):
        participant = self.repo.find_participant_by_token_hash(hash_token(token))
        if participant is None or participant.invite_expires_at is None or participant.invite_expires_at <= self.now():
            raise ForbiddenError("Invite token is invalid or expired.")
        event = self.repo.get_event(participant.event_id)
        if event is None or event.state != EventState.REGISTRATION_OPEN:
            raise ForbiddenError("Registration is not open.")
        return participant

    def _apply(self, participant, details):
        for field in ("full_name", "phone", "Address", "Wishlist"):
            if field in details:
                setattr(participant, field, details[field])
        if "full_name" not in details and "name" in details:
            participant.full_name = details["name"]
        participant.status = ParticipantStatus.REGISTERED
        self.repo.save_participant(participant)
        return participant

    def register(self, token, details):
        participant = self._participant(token)
        participant = self._apply(participant, details)
        event = self.repo.get_event(participant.event_id)
        _send(self.sender, registration_confirmed(participant.name, event.name), participant.email)
        return participant

    def update_registration(self, token, details):
        participant = self._participant(token)
        if participant.status != ParticipantStatus.REGISTERED:
            raise ForbiddenError("Participant has not registered.")
        return self._apply(participant, details)

    def withdraw_before_draw(self, token):
        participant = self._participant(token)
        participant.status = ParticipantStatus.WITHDRAWN
        self.repo.save_participant(participant)
        event = self.repo.get_event(participant.event_id)
        _send(self.sender, withdrawal_ack(participant.name, event.name), participant.email)
        return participant
