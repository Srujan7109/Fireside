from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request

from app.repositories.factory import get_repository
from app.services.auth_service import AuthService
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


def get_auth_service():
    return AuthService(get_repo(), get_email_sender(), get_clock())


def get_current_user(request: Request, service=Depends(get_auth_service)):
    authorization = request.headers.get("Authorization", "")
    scheme, _, token = authorization.partition(" ")
    user = service.get_user_from_token(token) if scheme.lower() == "bearer" and token else None
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user


def get_organizer_id(user=Depends(get_current_user)) -> str:
    return user.user_id


def get_event_participant(event_id: str, user=Depends(get_current_user), repo=Depends(get_repo)):
    participant = repo.find_participant_by_user(event_id, user.user_id)
    if participant is None:
        raise HTTPException(status_code=403, detail="You do not have a seat in this event.")
    if participant.status.value == "WITHDRAWN":
        raise HTTPException(status_code=403, detail="Withdrawn participants cannot access this resource.")
    return participant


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
