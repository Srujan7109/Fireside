from app.engine.validation import validate_input


def test_minimum_participant_count():
    assert validate_input(["a", "b"], []) == ["At least 3 participants are required."]


def test_duplicate_ids_are_reported():
    assert "Duplicate participant id: a." in validate_input(["a", "b", "a"], [])


def test_unknown_ids_in_restrictions_are_reported():
    errors = validate_input(["a", "b", "c"], [("x", "c"), ("a", "y")])
    assert "Restriction references unknown giver id: x." in errors
    assert "Restriction references unknown recipient id: y." in errors


def test_self_restriction_is_a_warning():
    errors = validate_input(["a", "b", "c"], [("a", "a")])
    assert errors == ["Warning: self-restriction for a ignored."]
