from collections.abc import Iterable

from .types import RestrictionPair


def verify_assignments(
    participant_ids: Iterable[str],
    blocked_pairs: set[RestrictionPair],
    assignments: dict[str, str],
) -> list[str]:
    ids = list(participant_ids)
    known_ids = set(ids)
    violations: list[str] = []

    for giver_id in ids:
        if giver_id not in assignments:
            violations.append(f"Missing assignment for giver: {giver_id}.")

    for giver_id in assignments:
        if giver_id not in known_ids:
            violations.append(f"Unknown giver id: {giver_id}.")

    recipient_counts: dict[str, int] = {}
    for recipient_id in assignments.values():
        recipient_counts[recipient_id] = recipient_counts.get(recipient_id, 0) + 1
    for recipient_id in ids:
        if recipient_counts.get(recipient_id, 0) == 0:
            violations.append(f"Missing assignment recipient: {recipient_id}.")
        elif recipient_counts[recipient_id] > 1:
            violations.append(f"Recipient assigned more than once: {recipient_id}.")
    for recipient_id in recipient_counts:
        if recipient_id not in known_ids:
            violations.append(f"Unknown recipient id: {recipient_id}.")

    for giver_id, recipient_id in assignments.items():
        if giver_id == recipient_id:
            violations.append(f"Self-assignment for {giver_id}.")
        if (giver_id, recipient_id) in blocked_pairs:
            violations.append(f"Blocked assignment: {giver_id} -> {recipient_id}.")

    return violations
