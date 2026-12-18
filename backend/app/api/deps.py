from datetime import datetime, timezone

from fastapi import HTTPException, Request

from app.core.config import AUTH_MODE, STUB_ORGANIZER_HEADER
from app.repositories.factory import get_repository
from app.services.draw_service import DrawService
from app.services.event_service import EventService
from app.services.participant_service import ParticipantService
from app.services.recovery_service import RecoveryService
from app.services.restriction_service import RestrictionService
from app.notifications.factory import get_email_sender


def get_repo():
    return get_repository()


def get_clock():
    return lambda: datetime.now(timezone.utc)


def get_organizer_id(request: Request) -> str:
    if AUTH_MODE == "cognito":
        raise NotImplementedError("Cognito authentication is not implemented.")
    if AUTH_MODE != "stub":
        raise RuntimeError(f"Unsupported AUTH_MODE: {AUTH_MODE}")
    organizer_id = request.headers.get(STUB_ORGANIZER_HEADER)
    if not organizer_id:
        raise HTTPException(status_code=401, detail="Organizer authentication required.")
    return organizer_id


def get_invite_token(request: Request) -> str:
    token = request.headers.get("X-Invite-Token")
    if not token:
        raise HTTPException(status_code=401, detail="Invite token required.")
    return token


def get_event_service():
    return EventService(get_repo(), now=get_clock())


def get_participant_service():
    return ParticipantService(get_repo(), now=get_clock(), sender=get_email_sender())


def get_restriction_service():
    return RestrictionService(get_repo(), now=get_clock())


def get_draw_service():
    return DrawService(get_repo(), clock=get_clock(), sender=get_email_sender())


def get_recovery_service():
    return RecoveryService(get_repo(), clock=get_clock(), sender=get_email_sender())
