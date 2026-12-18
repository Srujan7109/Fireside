from collections.abc import Iterable


MIN_PARTICIPANTS = 3


def validate_input(
    participant_ids: Iterable[str], restrictions: Iterable[tuple[str, str]]
) -> list[str]:
    ids = list(participant_ids)
    errors: list[str] = []
    known_ids = set(ids)

    if len(ids) < MIN_PARTICIPANTS:
        errors.append(f"At least {MIN_PARTICIPANTS} participants are required.")

    seen: set[str] = set()
    for participant_id in ids:
        if participant_id in seen:
            errors.append(f"Duplicate participant id: {participant_id}.")
        seen.add(participant_id)

    for giver_id, recipient_id in restrictions:
        if giver_id not in known_ids:
            errors.append(f"Restriction references unknown giver id: {giver_id}.")
        if recipient_id not in known_ids:
            errors.append(f"Restriction references unknown recipient id: {recipient_id}.")
        if giver_id == recipient_id:
            errors.append(f"Warning: self-restriction for {giver_id} ignored.")

    return errors
