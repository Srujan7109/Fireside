from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import (get_current_user, get_draw_service, get_event_participant,
    get_participant_service, get_recovery_service, get_repo, get_restriction_service)
from app.domain.enums import EventState, GiftStatus, ParticipantStatus

router = APIRouter(prefix="/api", tags=["participant"])


class RestrictionBody(BaseModel):
    blocked_participant_id: str


class GiftStatusBody(BaseModel):
    status: GiftStatus
    courier_name: str | None = None
    tracking_number: str | None = None
    tracking_url: str | None = None
    expected_delivery: datetime | None = None


class ClaimBody(BaseModel):
    token: str


@router.post("/invites/claim", tags=["invites"])
def claim(body: ClaimBody, user=Depends(get_current_user), service=Depends(get_participant_service)):
    return service.claim_seat(body.token, user.user_id)


@router.get("/events/{event_id}/me")
def profile(event_id: str, participant=Depends(get_event_participant), repo=Depends(get_repo)):
    event = repo.get_event(event_id)
    return {"participant_id": participant.id, "full_name": participant.name,
            "event_name": event.name, "budget": event.budget,
            "registration_deadline": event.registration_deadline, "dispatch_deadline": event.dispatch_deadline,
            "exchange_date": event.exchange_date, "event_state": event.state.value,
            "status": participant.status.value}


@router.post("/events/{event_id}/me/register")
def register(event_id: str, body: dict, participant=Depends(get_event_participant), service=Depends(get_participant_service)):
    return service.register(event_id, participant.id, body)


@router.put("/events/{event_id}/me/registration")
def update_registration(event_id: str, body: dict, participant=Depends(get_event_participant), service=Depends(get_participant_service)):
    return service.update_registration(event_id, participant.id, body)


@router.post("/events/{event_id}/me/restrictions")
def restriction(event_id: str, body: RestrictionBody, participant=Depends(get_event_participant), service=Depends(get_restriction_service)):
    service.add_participant_restriction(event_id, participant.id, body.blocked_participant_id)
    return {"status": "added"}


@router.get("/events/{event_id}/me/candidates")
def candidates(event_id: str, participant=Depends(get_event_participant), repo=Depends(get_repo)):
    rows = []
    for p in repo.list_participants(event_id):
        if p.id != participant.id and p.status == ParticipantStatus.REGISTERED:
            user = repo.get_user(p.user_id) if p.user_id else None
            rows.append({"seat_index": p.seat_index, "name": p.name,
                         "avatar": user.avatar if user else None})
    return rows


@router.post("/events/{event_id}/me/withdraw")
def withdraw(event_id: str, participant=Depends(get_event_participant), repo=Depends(get_repo), participant_service=Depends(get_participant_service), recovery=Depends(get_recovery_service)):
    event = repo.get_event(event_id)
    if event.state in {EventState.CREATED, EventState.REGISTRATION_OPEN, EventState.REGISTRATION_CLOSED, EventState.VALIDATION, EventState.READY_FOR_DRAW}:
        participant_service.withdraw(event_id, participant.id)
    else:
        recovery.withdraw_after_draw(event_id, participant.id)
    return {"status": "withdrawn"}


@router.get("/events/{event_id}/me/assignment")
def assignment(event_id: str, participant=Depends(get_event_participant), service=Depends(get_draw_service)):
    return service.get_my_assignment(event_id, participant.id)


@router.put("/events/{event_id}/me/gift-status")
def gift_status(event_id: str, body: GiftStatusBody, participant=Depends(get_event_participant), repo=Depends(get_repo)):
    event = repo.get_event(event_id)
    if event.state not in {EventState.ASSIGNMENTS_REVEALED, EventState.COMPLETED}:
        raise HTTPException(403, "Gift status is available after reveal.")
    participant.gift_status = body.status
    for key in ("courier_name", "tracking_number", "tracking_url", "expected_delivery"):
        setattr(participant, key, getattr(body, key))
    repo.save_participant(participant)
    return {"status": participant.gift_status.value}


@router.get("/events/{event_id}/me/incoming-status")
def incoming_status(event_id: str, participant=Depends(get_event_participant), repo=Depends(get_repo)):
    event = repo.get_event(event_id)
    if event.state not in {EventState.ASSIGNMENTS_REVEALED, EventState.COMPLETED}:
        raise HTTPException(403, "Assignments have not been revealed.")
    assignment = repo.get_assignment_for_recipient(event.id, participant.id)
    if assignment is None:
        raise HTTPException(404, "Incoming gift not found.")
    giver = repo.get_participant(assignment.giver_id)
    return {"status": giver.gift_status.value}


@router.post("/events/{event_id}/me/confirm-received")
def confirm_received(event_id: str, participant=Depends(get_event_participant), repo=Depends(get_repo)):
    event = repo.get_event(event_id)
    if event.state not in {EventState.ASSIGNMENTS_REVEALED, EventState.COMPLETED}:
        raise HTTPException(403, "Assignments have not been revealed.")
    assignment = repo.get_assignment_for_recipient(event.id, participant.id)
    if assignment is None:
        raise HTTPException(404, "Incoming gift not found.")
    giver = repo.get_participant(assignment.giver_id)
    giver.gift_status = GiftStatus.DELIVERED
    repo.save_participant(giver)
    return {"status": GiftStatus.DELIVERED.value}
