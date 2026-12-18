from app.engine.verifier import verify_assignments


IDS = ["a", "b", "c"]


def test_valid_assignments_have_no_violations():
    assert verify_assignments(IDS, set(), {"a": "b", "b": "c", "c": "a"}) == []


def test_missing_giver_and_recipient_are_reported():
    violations = verify_assignments(IDS, set(), {"a": "b", "b": "c"})
    assert "Missing assignment for giver: c." in violations
    assert "Missing assignment recipient: a." in violations


def test_duplicate_recipient_is_reported():
    violations = verify_assignments(IDS, set(), {"a": "b", "b": "b", "c": "a"})
    assert "Recipient assigned more than once: b." in violations


def test_self_assignment_is_reported():
    violations = verify_assignments(IDS, set(), {"a": "a", "b": "c", "c": "b"})
    assert "Self-assignment for a." in violations


def test_blocked_pair_is_reported():
    violations = verify_assignments(IDS, {("a", "b")}, {"a": "b", "b": "c", "c": "a"})
    assert "Blocked assignment: a -> b." in violations


def test_unknown_giver_and_recipient_are_reported():
    violations = verify_assignments(["a", "b"], set(), {"a": "b", "b": "x", "x": "a"})
    assert "Unknown giver id: x." in violations
    assert "Unknown recipient id: x." in violations
