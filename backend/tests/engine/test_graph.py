from app.engine.graph import build_eligibility, expand_restrictions


def test_directional_restriction_blocks_only_one_direction():
    blocked = expand_restrictions([("a", "b", False)])
    assert blocked == {("a", "b")}
    eligibility = build_eligibility(["a", "b", "c"], blocked)
    assert "b" not in eligibility["a"]
    assert "a" in eligibility["b"]


def test_mutual_restriction_blocks_both_directions():
    blocked = expand_restrictions([("a", "b", True)])
    assert blocked == {("a", "b"), ("b", "a")}
    eligibility = build_eligibility(["a", "b", "c"], blocked)
    assert "b" not in eligibility["a"]
    assert "a" not in eligibility["b"]


def test_eligibility_removes_self_edges():
    eligibility = build_eligibility(["a", "b", "c"], set())
    assert all(giver not in recipients for giver, recipients in eligibility.items())
