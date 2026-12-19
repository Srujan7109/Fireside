import hashlib
import secrets
from datetime import timedelta

from app.core.config import Settings
from app.core.errors import DuplicateError, NotFoundError, ValidationError
from app.domain.models import OtpChallenge, Session, User
from app.notifications.templates import otp_email


class AuthService:
    def __init__(self, repo, sender, clock):
        self.repo, self.sender, self.clock = repo, sender, clock

    @staticmethod
    def _email(email: str) -> str:
        return email.strip().lower()

    @staticmethod
    def _hash(value: str) -> str:
        return hashlib.sha256(value.encode()).hexdigest()

    def _issue_otp(self, user: User, purpose: str) -> None:
        fixed = Settings().dev_fixed_otp
        code = fixed if fixed and fixed.isdigit() and len(fixed) == 6 else f"{secrets.randbelow(1_000_000):06d}"
        self.repo.save_otp(OtpChallenge(user.email, self._hash(code), self.clock() + timedelta(minutes=10), 0, purpose))
        message = otp_email(user.full_name, code)
        self.sender.send(type(message)(user.email, message.subject, message.body_text))

    def signup(self, full_name: str, email: str, phone: str) -> dict[str, str]:
        email = self._email(email)
        if self.repo.find_user_by_email(email) or self.repo.find_user_by_phone(phone):
            raise DuplicateError("Email or phone already exists")
        user = User("user_" + secrets.token_hex(12), full_name.strip(), email, phone, {}, self.clock())
        self.repo.save_user(user)
        self._issue_otp(user, "signup")
        return {"status": "ok"}

    def request_login(self, email: str) -> dict[str, str]:
        user = self.repo.find_user_by_email(self._email(email))
        if user:
            self._issue_otp(user, "login")
        return {"status": "ok"}

    def verify(self, email: str, code: str) -> str:
        email = self._email(email)
        challenge = self.repo.get_otp(email)
        if challenge is None:
            raise ValidationError("Invalid or expired code")
        if challenge.attempts >= 5:
            self.repo.delete_otp(email)
            raise ValidationError("Challenge locked")
        if challenge.expires_at <= self.clock():
            self.repo.delete_otp(email)
            raise ValidationError("Invalid or expired code")
        if not secrets.compare_digest(challenge.code_hash, self._hash(code)):
            challenge.attempts += 1
            self.repo.save_otp(challenge)
            raise ValidationError("Invalid code")
        self.repo.delete_otp(email)
        user = self.repo.find_user_by_email(email)
        if user is None:
            raise NotFoundError("User not found")
        token = secrets.token_urlsafe(32)
        self.repo.save_session(Session(self._hash(token), user.user_id, self.clock() + timedelta(days=7)))
        return token

    def logout(self, token: str) -> None:
        self.repo.delete_session(self._hash(token))

    def get_user_from_token(self, token: str) -> User | None:
        session = self.repo.get_session_by_hash(self._hash(token))
        if session is None or session.expires_at <= self.clock():
            return None
        return self.repo.get_user(session.user_id)

    def update_profile(self, user_id: str, full_name: str, phone: str, avatar: dict) -> User:
        user = self.repo.get_user(user_id)
        if user is None:
            raise NotFoundError("User not found")
        other = self.repo.find_user_by_phone(phone)
        if other and other.user_id != user_id:
            raise DuplicateError("Phone already exists")
        user.full_name, user.phone, user.avatar = full_name.strip(), phone, avatar
        return self.repo.save_user(user)
