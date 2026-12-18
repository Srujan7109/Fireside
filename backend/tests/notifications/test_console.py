from app.notifications.base import EmailMessage, EmailSender
from app.notifications.console import ConsoleEmailSender


def test_console_sender_prints_and_stores_message(capsys) -> None:
    sender = ConsoleEmailSender()
    message = EmailMessage("test@example.com", "Hello", "Test body")

    assert sender.send(message) is True
    assert sender.outbox == [message]
    assert "test@example.com" in capsys.readouterr().out


def test_failing_sender_returns_false_instead_of_raising() -> None:
    class FailingSender(EmailSender):
        def _send(self, message: EmailMessage) -> bool:
            raise RuntimeError("send failed")

    assert FailingSender().send(EmailMessage("", "", "")) is False
