from datetime import datetime, timezone

from app.core.config import Settings
from app.domain.enums import EventState, ParticipantStatus
from app.notifications.templates import reminder


class ReminderService:
    WINDOWS = (48, 24, 2)

    def __init__(self, repo, sender=None, clock=None):
        self.repo = repo
        self.sender = sender
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def send_due_reminders(self) -> int:
        sent = 0
        app_url = Settings().app_base_url.rstrip("/")
        now = self.clock()
        for event in self.repo.list_events_in_state(EventState.REGISTRATION_OPEN):
            hours = (event.registration_deadline - now).total_seconds() / 3600
            window = next((w for w, lower in ((48, 24), (24, 2), (2, 0))
                           if lower < hours <= w), None)
            # Windows are 48h, 24h, and 2h wide, and each participant receives each once.
            for participant in self.repo.list_participants(event.id):
                if participant.status != ParticipantStatus.INVITED or window is None:
                    continue
                if window in participant.reminders_sent:
                    continue
                message = reminder(participant.name, event.name,
                                   event.registration_deadline.isoformat(), window,
                                   app_url + "/events/" + event.id)
                if not self.sender:
                    continue
                try:
                    delivered = self.sender.send(type(message)(participant.email, message.subject, message.body_text))
                except Exception:
                    delivered = False
                if delivered:
                    participant.reminders_sent.append(window)
                    self.repo.save_participant(participant)
                    sent += 1
        return sent
