from datetime import datetime, timedelta, timezone

import pytest

from app.core.errors import DuplicateError, ValidationError
from app.domain.models import User
from app.notifications.console import ConsoleEmailSender
from app.repositories.memory import InMemoryRepository
from app.services.auth_service import AuthService


class Clock:
    def __init__(self):
        self.value = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def __call__(self):
        return self.value


def setup(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.setenv("DEV_FIXED_OTP", "123456")
    repo, clock, sender = InMemoryRepository(), Clock(), ConsoleEmailSender()
    return AuthService(repo, sender, clock), repo, clock


def register(service, name="A", email="a@example.test", phone="+15550001"):
    service.signup(name, email, phone)
    return service.verify(email, "123456")


def test_signup_rejects_duplicate_email_and_phone(monkeypatch):
    service, _, _ = setup(monkeypatch)
    register(service)
    with pytest.raises(DuplicateError):
        service.signup("B", "A@EXAMPLE.TEST", "+15550002")
    with pytest.raises(DuplicateError):
        service.signup("B", "b@example.test", "+1 (555) 0001")


def test_wrong_code_lock_expiry_and_single_use(monkeypatch):
    service, repo, clock = setup(monkeypatch)
    register(service)
    service.request_login("a@example.test")
    for _ in range(5):
        with pytest.raises(ValidationError):
            service.verify("a@example.test", "000000")
    with pytest.raises(ValidationError):
        service.verify("a@example.test", "123456")
    service.request_login("a@example.test")
    clock.value += timedelta(minutes=11)
    with pytest.raises(ValidationError):
        service.verify("a@example.test", "123456")
    service.request_login("a@example.test")
    token = service.verify("a@example.test", "123456")
    assert service.get_user_from_token(token) is not None
    with pytest.raises(ValidationError):
        service.verify("a@example.test", "123456")


def test_unknown_login_is_generic_and_logout_revokes_session(monkeypatch):
    service, repo, _ = setup(monkeypatch)
    assert service.request_login("nobody@example.test") == {"status": "ok"}
    assert repo.get_otp("nobody@example.test") is None
    token = register(service)
    service.logout(token)
    assert service.get_user_from_token(token) is None


def test_profile_updates_phone_and_avatar(monkeypatch):
    service, repo, _ = setup(monkeypatch)
    token = register(service)
    user = service.get_user_from_token(token)
    updated = service.update_profile(user.user_id, "New Name", "+1 (555) 0009", {"color": "green"})
    assert updated.phone == "+15550009"
    assert repo.get_user(user.user_id).avatar == {"color": "green"}
    register(service, "B", "b@example.test", "+15550008")
    with pytest.raises(DuplicateError):
        service.update_profile(user.user_id, "Name", "+15550008", {})
