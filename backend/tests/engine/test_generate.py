import random

from app.engine import generate_assignments
from app.engine.graph import build_eligibility, expand_restrictions
from app.engine.verifier import verify_assignments


def _verify(result, participants, restrictions=()):
    blocked = expand_restrictions(restrictions)
    assert result.ok, result.explanation
    assert not verify_assignments(participants, blocked, result.assignments)


def test_unrestricted_sizes():
    for size in (3, 5, 10):
        people = [str(i) for i in range(size)]
        _verify(generate_assignments(people, [], seed=42), people)


def test_directional_and_mutual_restrictions():
    people = ["a", "b", "c", "d"]
    directional = [("a", "b", False)]
    mutual = [("a", "b", True)]
    _verify(generate_assignments(people, directional, seed=2), people, directional)
    _verify(generate_assignments(people, mutual, seed=2), people, mutual)
    assert "b" not in build_eligibility(people, expand_restrictions(directional))["a"]
    assert "a" not in build_eligibility(people, expand_restrictions(mutual))["b"]


def test_household_group_cannot_draw_each_other():
    people = ["a", "b", "c", "d", "e", "f", "g", "h"]
    restrictions = [(giver, recipient, True) for giver in people[:4] for recipient in people[:4] if giver != recipient]
    _verify(generate_assignments(people, restrictions, seed=3), people, restrictions)


def test_zero_options_and_hall_violation_are_infeasible():
    people = ["a", "b", "c"]
    zero = [("a", "b", False), ("a", "c", False)]
    result = generate_assignments(people, zero, seed=1)
    assert not result.ok and result.error_code == "INFEASIBLE"
    assert "a" in result.explanation and "a" in result.blocked_givers

    hall = [("a", "c", False), ("b", "c", False)]
    result = generate_assignments(people, hall, seed=1)
    assert not result.ok and result.error_code == "INFEASIBLE"
    assert {"a", "b"}.issubset(result.blocked_givers)


def test_seed_reproducibility_and_variation():
    people = [str(i) for i in range(10)]
    first = generate_assignments(people, [], seed=12)
    assert first.assignments == generate_assignments(people, [], seed=12).assignments
    assert any(generate_assignments(people, [], seed=i).assignments != first.assignments for i in range(13, 30))


def test_seeded_stress_results_verify():
    people = [str(i) for i in range(10)]
    for seed in range(500):
        result = generate_assignments(people, [], seed=seed)
        _verify(result, people)


def test_previous_assignments_are_soft_preferences():
    people = ["a", "b", "c"]
    previous = {"a": "b", "b": "c", "c": "a"}
    result = generate_assignments(people, [], previous_assignments=previous, seed=1)
    assert result.ok and result.assignments != previous

    impossible_preference = {"a": "b", "b": "a", "c": "a"}
    result = generate_assignments(people, [], previous_assignments=impossible_preference, seed=1)
    assert result.ok


def test_invalid_input_has_error_code():
    result = generate_assignments(["a", "b"], [], seed=1)
    assert not result.ok and result.error_code == "INVALID_INPUT"
