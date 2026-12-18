import random
from collections.abc import Iterable

from .graph import build_eligibility, expand_restrictions
from .matcher import explain_infeasible, find_matching
from .types import MatchResult, RestrictionPair
from .validation import validate_input
from .verifier import verify_assignments


def generate_assignments(
    participants: Iterable[str],
    restrictions: Iterable[tuple[str, str] | tuple[str, str, bool]],
    previous_assignments: dict[str, str] | None = None,
    seed: int | None = None,
) -> MatchResult:
    participant_ids = list(participants)
    restriction_items = list(restrictions)
    pairs = [(item[0], item[1]) for item in restriction_items]
    errors = validate_input(participant_ids, pairs)
    if errors:
        return MatchResult(False, {}, "INVALID_INPUT", " ".join(errors), [])

    expanded_items = [
        (item[0], item[1], item[2] if len(item) == 3 else False)
        for item in restriction_items
    ]
    blocked_pairs: set[RestrictionPair] = expand_restrictions(expanded_items)
    eligibility = build_eligibility(participant_ids, blocked_pairs)
    rng = random.Random(seed)

    assignments: dict[str, str] | None = None
    if previous_assignments:
        preferred_eligibility = {
            giver: options - ({previous_assignments[giver]} if giver in previous_assignments else set())
            for giver, options in eligibility.items()
        }
        assignments = find_matching(preferred_eligibility, rng)
    if assignments is None:
        assignments = find_matching(eligibility, rng)

    if assignments is None:
        explanation, blocked_givers = explain_infeasible(eligibility)
        return MatchResult(False, {}, "INFEASIBLE", explanation, blocked_givers)

    violations = verify_assignments(participant_ids, blocked_pairs, assignments)
    if violations:
        return MatchResult(False, {}, "VERIFICATION_FAILED", " ".join(violations), [])
    return MatchResult(True, assignments, None, None, [])
