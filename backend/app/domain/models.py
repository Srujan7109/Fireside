from dataclasses import dataclass, field
from datetime import datetime

from app.domain.enums import EventState, GiftStatus, ParticipantStatus, ProposalStatus, RestrictionSource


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
    organizer_id: str = ""
    draw_key: str | None = None
    seat_count: int = 6
    theme: str = "couch"


@dataclass
class Participant:
    id: str
    event_id: str
    name: str
    email: str
    status: ParticipantStatus = ParticipantStatus.INVITED
    gift_status: GiftStatus = GiftStatus.NOT_STARTED
    invite_token_hash: str | None = None
    invite_expires_at: datetime | None = None
    full_name: str | None = None
    phone: str | None = None
    address: "Address | None" = None
    wishlist: "Wishlist | None" = None
    courier_name: str | None = None
    tracking_number: str | None = None
    tracking_url: str | None = None
    expected_delivery: datetime | None = None
    reminders_sent: list[int] = field(default_factory=list)
    user_id: str | None = None
    seat_index: int = 1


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
class RecoveryProposal:
    proposal_id: str
    event_id: str
    based_on_version: int
    new_assignments: dict
    changed_givers: list
    flagged_locked: list
    withdrawn_ids: list
    status: ProposalStatus
    created_at: datetime


@dataclass
class AuditEntry:
    id: str
    event_id: str
    action: str
    timestamp: datetime
    actor: str | None = None
    detail: str = ""


@dataclass
class User:
    user_id: str
    full_name: str
    email: str
    phone: str
    avatar: dict
    created_at: datetime


@dataclass
class OtpChallenge:
    email: str
    code_hash: str
    expires_at: datetime
    attempts: int
    purpose: str


@dataclass
class Session:
    token_hash: str
    user_id: str
    expires_at: datetime
