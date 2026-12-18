from collections.abc import Iterable

from .types import RestrictionPair


RestrictionItem = tuple[str, str, bool]


def expand_restrictions(items: Iterable[RestrictionItem]) -> set[RestrictionPair]:
    pairs: set[RestrictionPair] = set()
    for first_id, second_id, mutual in items:
        pairs.add((first_id, second_id))
        if mutual:
            pairs.add((second_id, first_id))
    return pairs


def build_eligibility(
    participant_ids: Iterable[str], blocked_pairs: set[RestrictionPair]
) -> dict[str, set[str]]:
    ids = list(participant_ids)
    return {
        giver_id: {
            recipient_id
            for recipient_id in ids
            if recipient_id != giver_id and (giver_id, recipient_id) not in blocked_pairs
        }
        for giver_id in ids
    }
