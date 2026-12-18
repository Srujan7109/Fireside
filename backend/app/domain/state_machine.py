from app.core.errors import InvalidTransitionError
from app.domain.enums import EventState
from app.domain.models import Event


ALLOWED_TRANSITIONS: dict[EventState, set[EventState]] = {
    EventState.CREATED: {EventState.REGISTRATION_OPEN, EventState.CANCELLED},
    EventState.REGISTRATION_OPEN: {EventState.REGISTRATION_CLOSED, EventState.CANCELLED},
    EventState.REGISTRATION_CLOSED: {EventState.VALIDATION, EventState.CANCELLED},
    EventState.VALIDATION: {EventState.READY_FOR_DRAW, EventState.CANCELLED},
    EventState.READY_FOR_DRAW: {EventState.ASSIGNMENTS_GENERATED, EventState.CANCELLED},
    EventState.ASSIGNMENTS_GENERATED: {EventState.ASSIGNMENTS_REVEALED, EventState.CANCELLED},
    EventState.ASSIGNMENTS_REVEALED: {EventState.COMPLETED, EventState.CANCELLED},
    EventState.COMPLETED: set(),
    EventState.CANCELLED: {EventState.CANCELLED},
}


def can_transition(current: EventState, target: EventState) -> bool:
    return target in ALLOWED_TRANSITIONS[current]


def transition(event: Event, target: EventState) -> Event:
    if not can_transition(event.state, target):
        raise InvalidTransitionError(
            f"Cannot transition event from {event.state.value} to {target.value}"
        )
    event.state = target
    event.version += 1
    return event
