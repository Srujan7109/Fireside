import random

from app.engine.matcher import explain_infeasible, find_matching


def test_matcher_finds_complete_matching():
    eligibility = {"a": {"b", "c"}, "b": {"a", "c"}, "c": {"a", "b"}}
    result = find_matching(eligibility, random.Random(4))
    assert result is not None
    assert set(result) == set(eligibility)
    assert set(result.values()) == set(eligibility)


def test_explain_infeasible_reports_zero_options():
    explanation, blocked = explain_infeasible({"a": set(), "b": {"a"}})
    assert blocked == ["a"]
    assert "a" in explanation


def test_explain_infeasible_reports_hall_violation():
    explanation, blocked = explain_infeasible(
        {"a": {"x"}, "b": {"x"}, "c": {"y", "z"}}
    )
    assert set(blocked) == {"a", "b"}
    assert "a" in explanation and "b" in explanation
