from dataclasses import dataclass, field
from datetime import datetime

from app.domain.enums import EventState, GiftStatus, ParticipantStatus, RestrictionSource


@dataclass
class Event:
    id: str
    name: str
    budget: float
    registration_deadline: datetime
    dispatch_deadline: datetime
    exchange_date: datetime
    currency: str = "INR"
    state: EventState = EventState.CREATED
    version: int = 0


@dataclass
class Participant:
    id: str
    event_id: str
    name: str
    email: str
    status: ParticipantStatus = ParticipantStatus.INVITED
    gift_status: GiftStatus = GiftStatus.NOT_STARTED


@dataclass
class Address:
    line1: str
    city: str
    postal_code: str
    country: str
    line2: str = ""
    region: str = ""


@dataclass
class Wishlist:
    participant_id: str
    items: list[str] = field(default_factory=list)


@dataclass
class Restriction:
    giver_id: str
    recipient_id: str
    mutual: bool
    source: RestrictionSource


@dataclass
class Assignment:
    event_id: str
    giver_id: str
    recipient_id: str
    version: int


@dataclass
class AuditEntry:
    id: str
    event_id: str
    action: str
    timestamp: datetime
    actor_id: str | None = None
    details: dict[str, str] = field(default_factory=dict)
