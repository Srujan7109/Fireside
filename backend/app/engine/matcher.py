from collections.abc import Mapping
from random import Random


def _maximum_matching(
    eligibility: Mapping[str, set[str]], giver_order: list[str]
) -> tuple[dict[str, str], dict[str, str]]:
    recipient_to_giver: dict[str, str] = {}

    def place(giver: str, seen: set[str]) -> bool:
        for recipient in sorted(eligibility[giver]):
            if recipient in seen:
                continue
            seen.add(recipient)
            current = recipient_to_giver.get(recipient)
            if current is None or place(current, seen):
                recipient_to_giver[recipient] = giver
                return True
        return False

    for giver in giver_order:
        place(giver, set())
    giver_to_recipient = {giver: recipient for recipient, giver in recipient_to_giver.items()}
    return giver_to_recipient, recipient_to_giver


def find_matching(eligibility: Mapping[str, set[str]], rng: Random) -> dict[str, str] | None:
    givers = list(eligibility)
    rng.shuffle(givers)
    shuffled = {giver: list(eligibility[giver]) for giver in givers}
    for candidates in shuffled.values():
        rng.shuffle(candidates)

    recipient_to_giver: dict[str, str] = {}

    def place(giver: str, seen: set[str]) -> bool:
        for recipient in shuffled[giver]:
            if recipient in seen:
                continue
            seen.add(recipient)
            current = recipient_to_giver.get(recipient)
            if current is None or place(current, seen):
                recipient_to_giver[recipient] = giver
                return True
        return False

    for giver in givers:
        if not place(giver, set()):
            return None
    return {giver: recipient for recipient, giver in recipient_to_giver.items()}


def explain_infeasible(eligibility: Mapping[str, set[str]]) -> tuple[str, list[str]]:
    zero_option_givers = [giver for giver, options in eligibility.items() if not options]
    if zero_option_givers:
        names = ", ".join(zero_option_givers)
        return f"Giver(s) {names} have no allowed recipients.", zero_option_givers

    giver_to_recipient, recipient_to_giver = _maximum_matching(eligibility, list(eligibility))
    unmatched = [giver for giver in eligibility if giver not in giver_to_recipient]
    reachable_givers = set(unmatched)
    reachable_recipients: set[str] = set()
    queue = list(unmatched)
    while queue:
        giver = queue.pop()
        for recipient in eligibility[giver]:
            if giver_to_recipient.get(giver) == recipient or recipient in reachable_recipients:
                continue
            reachable_recipients.add(recipient)
            matched_giver = recipient_to_giver.get(recipient)
            if matched_giver is not None and matched_giver not in reachable_givers:
                reachable_givers.add(matched_giver)
                queue.append(matched_giver)

    blocked = sorted(reachable_givers)
    recipients = sorted({r for giver in blocked for r in eligibility[giver]})
    return (
        f"Givers {', '.join(blocked)} collectively have only {len(recipients)} allowed recipient(s): {', '.join(recipients)}.",
        blocked,
    )
