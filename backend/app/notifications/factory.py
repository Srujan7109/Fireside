from app.core.config import Settings
from app.notifications.console import ConsoleEmailSender

_sender = None


def get_email_sender():
    global _sender
    if _sender is None:
        backend = Settings().email_backend
        if backend != "console":
            raise ValueError(f"Unsupported EMAIL_BACKEND: {backend}")
        _sender = ConsoleEmailSender()
    return _sender
