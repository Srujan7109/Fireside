from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class EmailMessage:
    to: str
    subject: str
    body_text: str


class EmailSender(ABC):
    def send(self, message: EmailMessage) -> bool:
        try:
            return bool(self._send(message))
        except Exception:
            return False

    @abstractmethod
    def _send(self, message: EmailMessage) -> bool:
        """Send a message; failures may raise and are converted to False."""

