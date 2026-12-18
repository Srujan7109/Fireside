import pytest

from app.core.errors import InvalidTransitionError
from app.domain.enums import EventState
from app.domain.models import Event
from app.domain.state_machine import can_transition, transition


def make_event(state: EventState) -> Event:
    from datetime import datetime, timezone

    deadline = datetime(2027, 1, 1, tzinfo=timezone.utc)
    return Event("event-1", "Exchange", 1000, deadline, deadline, deadline, state=state)


def test_valid_transition_updates_state_and_version() -> None:
    event = make_event(EventState.CREATED)

    assert can_transition(event.state, EventState.REGISTRATION_OPEN)
    assert transition(event, EventState.REGISTRATION_OPEN) is event
    assert event.state is EventState.REGISTRATION_OPEN
    assert event.version == 1


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (EventState.CREATED, EventState.READY_FOR_DRAW),
        (EventState.COMPLETED, EventState.CANCELLED),
        (EventState.REGISTRATION_OPEN, EventState.COMPLETED),
    ],
)
def test_invalid_transition_raises(current: EventState, target: EventState) -> None:
    event = make_event(current)

    assert not can_transition(current, target)
    with pytest.raises(InvalidTransitionError):
        transition(event, target)


def test_cancellation_is_allowed_before_completion() -> None:
    for state in EventState:
        if state is not EventState.COMPLETED:
            assert can_transition(state, EventState.CANCELLED)
