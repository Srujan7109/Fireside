from app.notifications.base import EmailMessage, EmailSender


class ConsoleEmailSender(EmailSender):
    def __init__(self) -> None:
        self.outbox: list[EmailMessage] = []

    def _send(self, message: EmailMessage) -> bool:
        print(f"To: {message.to}\nSubject: {message.subject}\n\n{message.body_text}")
        self.outbox.append(message)
        return True
