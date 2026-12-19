from datetime import datetime, timezone

from app.core.errors import DuplicateError, ForbiddenError, NotFoundError, ValidationError
from app.core.security import generate_invite_token, hash_token, new_id
from app.domain.enums import EventState, ParticipantStatus
from app.domain.models import Participant
from app.core.config import Settings
from app.notifications.templates import invite as invite_email, registration_confirmed, withdrawal_ack


def _send(sender, message, recipient):
    if sender and recipient:
        try:
            sender.send(type(message)(recipient, message.subject, message.body_text))
        except Exception:
            pass


class ParticipantService:
    def __init__(self, repo, now=None, sender=None):
        self.repo, self.now, self.sender = repo, now or (lambda: datetime.now(timezone.utc)), sender

    def _event(self, event_id, organizer_id):
        event = self.repo.get_event(event_id)
        if event is None:
            raise NotFoundError("Event not found.")
        if event.organizer_id != organizer_id:
            raise ForbiddenError("Organizer does not own this event.")
        if event.state != EventState.REGISTRATION_OPEN:
            raise ForbiddenError("Registration is not open.")
        return event

    def invite(self, event_id, organizer_id, seat_index, name, email=None):
        event = self._event(event_id, organizer_id)
        if not 1 <= seat_index <= event.seat_count:
            raise ValidationError("Seat is outside the event.")
        if any(p.seat_index == seat_index for p in self.repo.list_participants(event_id)):
            raise DuplicateError("Seat is already occupied.")
        token = generate_invite_token()
        participant = Participant(new_id("participant"), event_id, name, email or "",
                                  invite_token_hash=hash_token(token), invite_expires_at=event.registration_deadline,
                                  seat_index=seat_index)
        self.repo.save_participant(participant)
        url = Settings().app_base_url.rstrip("/") + "/join?token=" + token
        if email:
            _send(self.sender, invite_email(name, event.name, event.budget, event.currency,
                                            event.registration_deadline.isoformat(), url), email)
        return token

    def claim_seat(self, token, user_id):
        participant = self.repo.find_participant_by_token_hash(hash_token(token))
        if participant is None or participant.invite_expires_at is None or participant.invite_expires_at <= self.now():
            raise ForbiddenError("Invite token is invalid or expired.")
        if participant.user_id is not None:
            if participant.user_id != user_id:
                raise ForbiddenError("Seat has already been claimed.")
            return {"event_id": participant.event_id, "seat_index": participant.seat_index}
        event = self.repo.get_event(participant.event_id)
        if event is None or event.state != EventState.REGISTRATION_OPEN:
            raise ForbiddenError("Registration is not open.")
        participant.user_id = user_id
        self.repo.save_participant(participant)
        return {"event_id": participant.event_id, "seat_index": participant.seat_index}

    def join_as_organizer(self, event_id, organizer_id, seat_index):
        event = self._event(event_id, organizer_id)
        if not 1 <= seat_index <= event.seat_count:
            raise ValidationError("Seat is outside the event.")
        user = self.repo.get_user(organizer_id)
        if user is None:
            raise NotFoundError("Organizer account not found.")
        participant = Participant(new_id("participant"), event_id, user.full_name, user.email,
                                  user_id=organizer_id, seat_index=seat_index)
        return self.repo.save_participant(participant)

    def _participant(self, event_id, participant_id):
        participant = self.repo.get_participant(participant_id)
        if participant is None or participant.event_id != event_id:
            raise ForbiddenError("You do not have a seat in this event.")
        if participant.status == ParticipantStatus.WITHDRAWN:
            raise ForbiddenError("Withdrawn participants cannot access this resource.")
        return participant

    def _apply(self, participant, details):
        for field in ("full_name", "phone", "address", "wishlist"):
            if field in details:
                setattr(participant, field, details[field])
        if "full_name" in details:
            participant.name = details["full_name"]
        participant.status = ParticipantStatus.REGISTERED
        return self.repo.save_participant(participant)

    def register(self, event_id, participant_id, details):
        participant = self._participant(event_id, participant_id)
        event = self.repo.get_event(event_id)
        if event.state != EventState.REGISTRATION_OPEN:
            raise ForbiddenError("Registration is not open.")
        result = self._apply(participant, details)
        _send(self.sender, registration_confirmed(result.name, event.name), result.email)
        return result

    def update_registration(self, event_id, participant_id, details):
        participant = self._participant(event_id, participant_id)
        if participant.status != ParticipantStatus.REGISTERED:
            raise ForbiddenError("Participant has not registered.")
        return self._apply(participant, details)

    def withdraw(self, event_id, participant_id):
        participant = self._participant(event_id, participant_id)
        participant.status = ParticipantStatus.WITHDRAWN
        self.repo.save_participant(participant)
        event = self.repo.get_event(event_id)
        _send(self.sender, withdrawal_ack(participant.name, event.name), participant.email)
        return participant
