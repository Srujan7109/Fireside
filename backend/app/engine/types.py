from dataclasses import dataclass


RestrictionPair = tuple[str, str]


@dataclass
class MatchResult:
    ok: bool
    assignments: dict[str, str]
    error_code: str | None
    explanation: str | None
    blocked_givers: list[str]
