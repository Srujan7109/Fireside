from datetime import datetime
from hashlib import sha256

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import (get_draw_service, get_invite_token, get_participant_service,
                          get_recovery_service, get_repo, get_restriction_service)
from app.domain.enums import EventState, GiftStatus, ParticipantStatus

router = APIRouter(prefix="/api/me", tags=["participant"])


class RestrictionBody(BaseModel):
    blocked_participant_id: str


class GiftStatusBody(BaseModel):
    status: GiftStatus
    courier_name: str | None = None
    tracking_number: str | None = None
    tracking_url: str | None = None
    expected_delivery: datetime | None = None


def _participant(token, repo):
    participant = repo.find_participant_by_token_hash(sha256(token.encode()).hexdigest())
    if participant is None:
        raise HTTPException(403, "Invite token is invalid.")
    if participant.invite_expires_at is None or participant.invite_expires_at <= datetime.now(participant.invite_expires_at.tzinfo):
        raise HTTPException(403, "Invite token is expired.")
    if participant.status == ParticipantStatus.WITHDRAWN:
        raise HTTPException(403, "Withdrawn participants cannot access this resource.")
    return participant


@router.get("")
def profile(token=Depends(get_invite_token), repo=Depends(get_repo)):
    participant = _participant(token, repo)
    event = repo.get_event(participant.event_id)
    return {"participant_id": participant.id, "full_name": getattr(participant, "full_name", None) or participant.name,
            "event_name": event.name, "budget": event.budget,
            "registration_deadline": event.registration_deadline, "dispatch_deadline": event.dispatch_deadline,
            "exchange_date": event.exchange_date, "event_state": event.state.value,
            "status": participant.status.value}


@router.post("/register")
def register(body: dict, token=Depends(get_invite_token), service=Depends(get_participant_service)):
    participant = service.register(token, body)
    participant.address = getattr(participant, "Address", participant.address)
    participant.wishlist = getattr(participant, "Wishlist", participant.wishlist)
    return participant


@router.put("/registration")
def update_registration(body: dict, token=Depends(get_invite_token), service=Depends(get_participant_service)):
    participant = service.update_registration(token, body)
    participant.address = getattr(participant, "Address", participant.address)
    participant.wishlist = getattr(participant, "Wishlist", participant.wishlist)
    return participant


@router.post("/restrictions")
def restriction(body: RestrictionBody, token=Depends(get_invite_token), service=Depends(get_restriction_service)):
    service.add_participant_restriction(token, body.blocked_participant_id)
    return {"status": "added"}


@router.get("/candidates")
def candidates(token=Depends(get_invite_token), repo=Depends(get_repo)):
    participant = _participant(token, repo)
    return [{"participant_id": p.id, "full_name": getattr(p, "full_name", None) or p.name}
            for p in repo.list_participants(participant.event_id)
            if p.id != participant.id and p.status == ParticipantStatus.REGISTERED]


@router.post("/withdraw")
def withdraw(token=Depends(get_invite_token), repo=Depends(get_repo), participant_service=Depends(get_participant_service), recovery=Depends(get_recovery_service)):
    participant = _participant(token, repo)
    event = repo.get_event(participant.event_id)
    if event.state in {EventState.CREATED, EventState.REGISTRATION_OPEN, EventState.REGISTRATION_CLOSED, EventState.VALIDATION, EventState.READY_FOR_DRAW}:
        participant_service.withdraw_before_draw(token)
    else:
        recovery.withdraw_after_draw(token)
    return {"status": "withdrawn"}


@router.get("/assignment")
def assignment(token=Depends(get_invite_token), service=Depends(get_draw_service)):
    return service.get_my_assignment(token)


@router.put("/gift-status")
def gift_status(body: GiftStatusBody, token=Depends(get_invite_token), repo=Depends(get_repo)):
    participant = _participant(token, repo)
    event = repo.get_event(participant.event_id)
    if event.state not in {EventState.ASSIGNMENTS_REVEALED, EventState.COMPLETED}:
        raise HTTPException(403, "Gift status is available after reveal.")
    participant.gift_status = body.status
    for key in ("courier_name", "tracking_number", "tracking_url", "expected_delivery"):
        setattr(participant, key, getattr(body, key))
    repo.save_participant(participant)
    return {"status": participant.gift_status.value}


@router.get("/incoming-status")
def incoming_status(token=Depends(get_invite_token), repo=Depends(get_repo)):
    participant = _participant(token, repo)
    event = repo.get_event(participant.event_id)
    if event.state not in {EventState.ASSIGNMENTS_REVEALED, EventState.COMPLETED}:
        raise HTTPException(403, "Assignments have not been revealed.")
    assignment = repo.get_assignment_for_recipient(event.id, participant.id)
    if assignment is None:
        raise HTTPException(404, "Incoming gift not found.")
    giver = repo.get_participant(assignment.giver_id)
    return {"status": giver.gift_status.value}


@router.post("/confirm-received")
def confirm_received(token=Depends(get_invite_token), repo=Depends(get_repo)):
    participant = _participant(token, repo)
    event = repo.get_event(participant.event_id)
    if event.state not in {EventState.ASSIGNMENTS_REVEALED, EventState.COMPLETED}:
        raise HTTPException(403, "Assignments have not been revealed.")
    assignment = repo.get_assignment_for_recipient(event.id, participant.id)
    if assignment is None:
        raise HTTPException(404, "Incoming gift not found.")
    giver = repo.get_participant(assignment.giver_id)
    giver.gift_status = GiftStatus.DELIVERED
    repo.save_participant(giver)
    return {"status": GiftStatus.DELIVERED.value}
