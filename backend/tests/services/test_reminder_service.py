from datetime import datetime, timedelta, timezone

from app.domain.enums import EventState, ParticipantStatus
from app.domain.models import Event, Participant
from app.notifications.base import EmailSender
from app.services.reminder_service import ReminderService


class Repo:
    def __init__(self, event, people): self.event, self.people = event, people
    def list_events_in_state(self, state): return [self.event] if self.event.state == state else []
    def list_participants(self, event_id): return self.people
    def save_participant(self, participant): return participant


class Sender(EmailSender):
    def __init__(self): self.messages = []
    def _send(self, message): self.messages.append(message); return True


def test_reminder_window_sent_once_and_registered_people_skipped():
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    deadline = now + timedelta(hours=48)
    event = Event("e", "Party", 20, deadline, deadline + timedelta(days=1), deadline + timedelta(days=2), state=EventState.REGISTRATION_OPEN)
    people = [Participant("i", "e", "Invitee", "invite@example.test"),
              Participant("r", "e", "Registered", "registered@example.test", status=ParticipantStatus.REGISTERED)]
    repo, sender = Repo(event, people), Sender()
    service = ReminderService(repo, sender, lambda: now)
    assert service.send_due_reminders() == 1
    assert service.send_due_reminders() == 0
    assert people[0].reminders_sent == [48]
    assert len(sender.messages) == 1
    assert sender.messages[0].to == "invite@example.test"
    assert "use your original invite link" in sender.messages[0].body_text.lower()
