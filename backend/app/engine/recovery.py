import random
from collections.abc import Iterable
from dataclasses import dataclass

from .graph import build_eligibility, expand_restrictions
from .matcher import explain_infeasible
from .types import RestrictionPair
from .verifier import verify_assignments


@dataclass
class RecoveryResult:
    ok: bool
    new_assignments: dict[str, str]
    changed_givers: list[str]
    kept_givers: list[str]
    flagged_locked: list[str]
    error_code: str | None = None
    explanation: str | None = None


def _minimum_cost_matching(
    eligibility: dict[str, set[str]],
    current_assignments: dict[str, str],
    rng: random.Random,
) -> dict[str, str] | None:
    givers = list(eligibility)
    recipients = list(givers)
    rng.shuffle(givers)
    rng.shuffle(recipients)
    source = 0
    giver_start = 1
    recipient_start = giver_start + len(givers)
    sink = recipient_start + len(recipients)
    graph: list[list[list[int]]] = [[] for _ in range(sink + 1)]

    def add_edge(start: int, end: int, capacity: int, cost: int) -> None:
        forward = [end, capacity, cost, len(graph[end])]
        reverse = [start, 0, -cost, len(graph[start])]
        graph[start].append(forward)
        graph[end].append(reverse)

    giver_nodes = {giver: giver_start + i for i, giver in enumerate(givers)}
    recipient_nodes = {recipient: recipient_start + i for i, recipient in enumerate(recipients)}
    for giver in givers:
        add_edge(source, giver_nodes[giver], 1, 0)
        options = list(eligibility[giver])
        rng.shuffle(options)
        for recipient in options:
            cost = 0 if current_assignments.get(giver) == recipient else 1
            add_edge(giver_nodes[giver], recipient_nodes[recipient], 1, cost)
    for recipient in recipients:
        add_edge(recipient_nodes[recipient], sink, 1, 0)

    flow = 0
    while flow < len(givers):
        distance: list[int | None] = [None] * len(graph)
        previous: list[tuple[int, int] | None] = [None] * len(graph)
        distance[source] = 0
        for _ in range(len(graph) - 1):
            changed = False
            for node, edges in enumerate(graph):
                if distance[node] is None:
                    continue
                for edge_index, edge in enumerate(edges):
                    end, capacity, cost, _ = edge
                    candidate = distance[node] + cost
                    if capacity and (distance[end] is None or candidate < distance[end]):
                        distance[end] = candidate
                        previous[end] = (node, edge_index)
                        changed = True
            if not changed:
                break
        if previous[sink] is None:
            return None
        node = sink
        while node != source:
            prior, edge_index = previous[node]  # type: ignore[misc]
            edge = graph[prior][edge_index]
            edge[1] -= 1
            graph[node][edge[3]][1] += 1
            node = prior
        flow += 1

    result: dict[str, str] = {}
    for giver in givers:
        for edge in graph[giver_nodes[giver]]:
            end, capacity, _, _ = edge
            if end in recipient_nodes.values() and capacity == 0:
                result[giver] = recipients[end - recipient_start]
                break
    return result


def propose_recovery(
    participant_ids: Iterable[str],
    restrictions: Iterable[tuple[str, str] | tuple[str, str, bool]],
    current_assignments: dict[str, str],
    withdrawn_ids: Iterable[str],
    locked_givers: Iterable[str] = (),
    seed: int | None = None,
) -> RecoveryResult:
    all_ids = list(participant_ids)
    withdrawn = set(withdrawn_ids)
    remaining = [participant for participant in all_ids if participant not in withdrawn]
    locked = set(locked_givers)
    flagged = sorted(giver for giver in locked if current_assignments.get(giver) in withdrawn)
    if len(remaining) < 3:
        return RecoveryResult(False, {}, [], [], flagged, "TOO_FEW", "At least 3 participants must remain.")

    expanded = expand_restrictions(
        (item[0], item[1], item[2] if len(item) == 3 else False) for item in restrictions
    )
    remaining_blocked: set[RestrictionPair] = {
        (giver, recipient)
        for giver, recipient in expanded
        if giver in remaining and recipient in remaining
    }
    eligibility = build_eligibility(remaining, remaining_blocked)
    assignments = _minimum_cost_matching(eligibility, current_assignments, random.Random(seed))
    if assignments is None:
        explanation, _ = explain_infeasible(eligibility)
        return RecoveryResult(False, {}, [], [], flagged, "INFEASIBLE", explanation)

    violations = verify_assignments(remaining, remaining_blocked, assignments)
    if violations:
        return RecoveryResult(False, {}, [], [], flagged, "VERIFICATION_FAILED", " ".join(violations))
    kept = [giver for giver in remaining if current_assignments.get(giver) == assignments[giver]]
    changed = [giver for giver in remaining if current_assignments.get(giver) != assignments[giver]]
    return RecoveryResult(True, assignments, changed, kept, flagged)
