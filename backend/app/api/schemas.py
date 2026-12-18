from datetime import datetime
from pydantic import BaseModel, Field


class EventCreateRequest(BaseModel):
    name: str
    budget: float = Field(gt=0)
    registration_deadline: datetime
    dispatch_deadline: datetime
    exchange_date: datetime


class EventResponse(BaseModel):
    id: str
    name: str
    organizer_id: str
    state: str
    budget: float
    registration_deadline: datetime
    dispatch_deadline: datetime
    exchange_date: datetime


class InviteRequest(BaseModel):
    name: str
    email: str


class InviteResponse(BaseModel):
    invite_token: str
    invite_url: str


class ParticipantResponse(BaseModel):
    id: str
    name: str
    email: str
    status: str
    registered: bool


class SummaryResponse(BaseModel):
    invited: int
    registered: int
    incomplete: int = 0
    withdrawn: int = 0


class RestrictionRequest(BaseModel):
    a: str
    b: str
    mutual: bool = False


class RestrictionResponse(BaseModel):
    a: str
    b: str
    mutual: bool


class ValidationResponse(BaseModel):
    valid: bool
    message: str | None = None
    details: list[str] = Field(default_factory=list)


class DrawResponse(BaseModel):
    status: str
    assignment_count: int | None = None
    version: int | None = None


class StateResponse(BaseModel):
    state: str


class RecoveryResponse(BaseModel):
    summary: dict[str, int | str | bool | None]


class AuditResponse(BaseModel):
    action: str
    actor: str | None
    timestamp: datetime
