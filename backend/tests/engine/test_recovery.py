import itertools
import random

from app.engine import propose_recovery
from app.engine.graph import expand_restrictions
from app.engine.verifier import verify_assignments


def test_recovery_keeps_all_possible_edges_in_cycle_example() -> None:
    ids = list("ABCDE")
    current = {"A": "B", "B": "C", "C": "D", "D": "E", "E": "A"}
    result = propose_recovery(ids, [], current, ["C"], seed=1)
    assert result.ok
    assert result.new_assignments == {"A": "B", "B": "D", "D": "E", "E": "A"}
    assert result.changed_givers == ["B"]


def test_withdrawn_giver_and_recipient_are_removed() -> None:
    ids = list("ABCDE")
    current = {"A": "B", "B": "C", "C": "D", "D": "E", "E": "A"}
    result = propose_recovery(ids, [], current, ["B"], seed=3)
    assert result.ok
    assert set(result.new_assignments) == set(ids) - {"B"}
    assert "B" not in result.new_assignments.values()


def test_two_withdrawals() -> None:
    ids = list("ABCDEF")
    current = dict(zip(ids, ids[1:] + ids[:1]))
    result = propose_recovery(ids, [], current, ["B", "E"], seed=4)
    assert result.ok
    assert set(result.new_assignments) == set(ids) - {"B", "E"}
    assert set(result.new_assignments.values()) == set(ids) - {"B", "E"}


def test_infeasible_recovery_has_explanation() -> None:
    ids = list("ABCDE")
    restrictions = [(giver, recipient) for giver in ids for recipient in ids if giver != recipient]
    result = propose_recovery(ids, restrictions, {}, ["E"])
    assert not result.ok
    assert result.error_code == "INFEASIBLE"
    assert result.explanation


def test_restrictions_are_respected() -> None:
    ids = list("ABCDE")
    current = {"A": "B", "B": "C", "C": "D", "D": "E", "E": "A"}
    result = propose_recovery(ids, [("A", "B", True)], current, ["C"], seed=2)
    assert result.ok
    blocked = expand_restrictions([("A", "B", True)])
    assert not verify_assignments(["A", "B", "D", "E"], blocked, result.new_assignments)


def test_locked_giver_withdrawn_recipient_is_flagged() -> None:
    ids = list("ABCDE")
    current = {"A": "B", "B": "C", "C": "D", "D": "E", "E": "A"}
    result = propose_recovery(ids, [], current, ["C"], ["B"], seed=1)
    assert result.ok
    assert result.flagged_locked == ["B"]


def test_fewer_than_three_remaining() -> None:
    result = propose_recovery(list("ABCDE"), [], {}, ["A", "B", "C"])
    assert not result.ok
    assert result.error_code == "TOO_FEW"


def _brute_force_best_kept(ids: list[str], blocked: set[tuple[str, str]], current: dict[str, str]) -> int:
    best = -1
    for recipients in itertools.permutations(ids):
        assignments = dict(zip(ids, recipients))
        if verify_assignments(ids, blocked, assignments):
            continue
        kept = sum(current.get(giver) == recipient for giver, recipient in assignments.items())
        best = max(best, kept)
    return best


def test_seeded_random_scenarios_are_valid_and_minimum_change() -> None:
    rng = random.Random(1902)
    for _ in range(300):
        size = rng.randint(3, 6)
        ids = [str(index) for index in range(size)]
        current = dict(zip(ids, ids[1:] + ids[:1]))
        withdrawn = rng.sample(ids, rng.randint(0, size - 3))
        remaining = [item for item in ids if item not in withdrawn]
        restrictions = [
            (giver, recipient)
            for giver in ids
            for recipient in ids
            if giver != recipient and rng.random() < 0.16
        ]
        result = propose_recovery(ids, restrictions, current, withdrawn, seed=rng.randrange(100000))
        if not result.ok:
            assert result.error_code == "INFEASIBLE"
            continue
        blocked = expand_restrictions((giver, recipient, False) for giver, recipient in restrictions)
        assert not verify_assignments(remaining, blocked, result.new_assignments)
        assert len(result.changed_givers) <= len(remaining) - _brute_force_best_kept(remaining, blocked, current)
