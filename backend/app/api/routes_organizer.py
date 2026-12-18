from dataclasses import asdict, is_dataclass
from urllib.parse import quote

from fastapi import APIRouter, Depends, Header, HTTPException

from app.api.deps import (get_draw_service, get_event_service, get_organizer_id,
    get_recovery_service, get_repo, get_restriction_service, get_participant_service)
from app.api.schemas import (AuditResponse, DrawResponse, EventCreateRequest,
    EventResponse, InviteRequest, InviteResponse, ParticipantResponse,
    RecoveryResponse, RestrictionRequest, RestrictionResponse, StateResponse,
    SummaryResponse, ValidationResponse)

router = APIRouter(prefix="/api/events", tags=["organizer"])


def _dict(value):
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, dict):
        return value
    return vars(value)


def _without_internal(value):
    if isinstance(value, dict):
        return {key: _without_internal(item) for key, item in value.items() if key != "_notify_givers"}
    if isinstance(value, list):
        return [_without_internal(item) for item in value]
    return value


def _event(value):
    d = _dict(value)
    return {"id": d.get("event_id", d.get("id")), "name": d["name"],
        "organizer_id": d["organizer_id"], "state": str(getattr(d.get("state"), "value", d.get("state"))),
        "budget": d["budget"], "registration_deadline": d["registration_deadline"],
        "dispatch_deadline": d["dispatch_deadline"], "exchange_date": d["exchange_date"]}


def _owned(event_id, organizer_id, repo):
    event = repo.get_event(event_id)
    if event is None:
        raise HTTPException(404, "Event not found.")
    if _dict(event)["organizer_id"] != organizer_id:
        raise HTTPException(403, "Organizer does not own this event.")
    return event


@router.post("", response_model=EventResponse)
def create_event(body: EventCreateRequest, organizer_id=Depends(get_organizer_id), service=Depends(get_event_service)):
    return _event(service.create_event(organizer_id, body.name, body.budget, body.registration_deadline, body.dispatch_deadline, body.exchange_date))


@router.get("", response_model=list[EventResponse])
def mine(organizer_id=Depends(get_organizer_id), repo=Depends(get_repo)):
    return [_event(e) for e in repo.list_events_by_organizer(organizer_id)]


@router.get("/{event_id}", response_model=EventResponse)
def details(event_id: str, organizer_id=Depends(get_organizer_id), repo=Depends(get_repo)):
    return _event(_owned(event_id, organizer_id, repo))


@router.post("/{event_id}/open", response_model=StateResponse)
def open_event(event_id: str, organizer_id=Depends(get_organizer_id), service=Depends(get_event_service)):
    value = service.open_registration(event_id, organizer_id)
    state = _dict(value).get("state", value) if not isinstance(value, (str,)) else value
    return {"state": str(getattr(state, "value", state))}


@router.post("/{event_id}/close", response_model=StateResponse)
def close_event(event_id: str, organizer_id=Depends(get_organizer_id), service=Depends(get_event_service)):
    value = service.close_registration(event_id, organizer_id)
    state = _dict(value).get("state", value) if not isinstance(value, (str,)) else value
    return {"state": str(getattr(state, "value", state))}


@router.post("/{event_id}/invite", response_model=InviteResponse)
def invite(event_id: str, body: InviteRequest, organizer_id=Depends(get_organizer_id), service=Depends(get_participant_service)):
    result = service.invite(event_id, organizer_id, body.name, str(body.email))
    if isinstance(result, str):
        token = result
    else:
        d = _dict(result)
        token = d.get("invite_token", d.get("token"))
    return {"invite_token": token, "invite_url": f"/register/{quote(token)}"}


@router.get("/{event_id}/summary", response_model=SummaryResponse)
def summary(event_id: str, organizer_id=Depends(get_organizer_id), service=Depends(get_event_service)):
    result = service.get_registration_summary(event_id, organizer_id)
    d = _dict(result)
    return {k: d[k] for k in ("total", "invited", "registered", "withdrawn") if k in d}


@router.get("/{event_id}/participants", response_model=list[ParticipantResponse])
def participants(event_id: str, organizer_id=Depends(get_organizer_id), repo=Depends(get_repo)):
    _owned(event_id, organizer_id, repo)
    rows = []
    for item in repo.list_participants(event_id):
        d = _dict(item)
        status = str(getattr(d.get("status"), "value", d.get("status", "invited")))
        rows.append({"id": d.get("participant_id", d.get("id")), "name": d["name"], "email": d["email"],
                     "status": status, "registered": bool(d.get("registered", status.lower() == "registered"))})
    return rows


@router.post("/{event_id}/restrictions", response_model=RestrictionResponse)
def add_restriction(event_id: str, body: RestrictionRequest, organizer_id=Depends(get_organizer_id), service=Depends(get_restriction_service)):
    result = service.add_organizer_restriction(event_id, organizer_id, body.a, body.b, body.mutual)
    return {"a": body.a, "b": body.b, "mutual": body.mutual} if result is None else result


@router.get("/{event_id}/restrictions", response_model=list[RestrictionResponse])
def restrictions(event_id: str, organizer_id=Depends(get_organizer_id), repo=Depends(get_repo)):
    _owned(event_id, organizer_id, repo)
    return [{"a": x.giver_id, "b": x.recipient_id, "mutual": x.mutual} for x in repo.list_restrictions(event_id)]


@router.post("/{event_id}/validate", response_model=ValidationResponse)
def validate(event_id: str, organizer_id=Depends(get_organizer_id), service=Depends(get_event_service)):
    errors = service.run_validation(event_id, organizer_id)
    return {"valid": not bool(errors), "details": [str(error) for error in errors]}


@router.post("/{event_id}/draw", response_model=DrawResponse)
def draw(event_id: str, idempotency_key: str | None = Header(None, alias="Idempotency-Key"), organizer_id=Depends(get_organizer_id), service=Depends(get_draw_service)):
    if not idempotency_key:
        raise HTTPException(400, "Idempotency-Key header required.")
    result = service.generate(event_id, organizer_id, idempotency_key)
    d = _dict(result)
    return {k: d[k] for k in ("status", "assignment_count", "version") if k in d}


@router.post("/{event_id}/reveal", response_model=StateResponse)
def reveal(event_id: str, organizer_id=Depends(get_organizer_id), service=Depends(get_draw_service)):
    value = service.reveal(event_id, organizer_id)
    state = _dict(value).get("state", value) if not isinstance(value, (str,)) else value
    return {"state": str(getattr(state, "value", state))}


@router.post("/{event_id}/cancel", response_model=StateResponse)
def cancel(event_id: str, organizer_id=Depends(get_organizer_id), service=Depends(get_event_service)):
    value = service.cancel_event(event_id, organizer_id)
    return {"state": str(getattr(value, "value", value))}


@router.get("/{event_id}/recovery", response_model=RecoveryResponse)
def recovery(event_id: str, organizer_id=Depends(get_organizer_id), service=Depends(get_recovery_service)):
    return {"summary": _without_internal(service.get_proposal_summary(event_id, organizer_id))}


@router.post("/{event_id}/recovery/{proposal_id}/approve", response_model=StateResponse)
def approve(event_id: str, proposal_id: str, organizer_id=Depends(get_organizer_id), service=Depends(get_recovery_service)):
    result = service.approve(event_id, organizer_id, proposal_id)
    return {"state": str(getattr(result, "value", result))}


@router.post("/{event_id}/recovery/{proposal_id}/reject", response_model=StateResponse)
def reject(event_id: str, proposal_id: str, organizer_id=Depends(get_organizer_id), service=Depends(get_recovery_service)):
    result = service.reject(event_id, organizer_id, proposal_id)
    return {"state": str(getattr(result, "value", result))}


@router.get("/{event_id}/audit", response_model=list[AuditResponse])
def audit(event_id: str, organizer_id=Depends(get_organizer_id), repo=Depends(get_repo)):
    _owned(event_id, organizer_id, repo)
    return [{k: _dict(x)[k] for k in ("action", "actor", "timestamp")} for x in repo.list_audit(event_id)]
