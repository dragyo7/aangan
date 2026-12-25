"""Deterministic graph-based kinship/Rishta engine.

No LLMs are used anywhere in this module. Relationships are derived strictly
from structured parent, spouse, and sibling edges, with explicit ambiguity
reporting when paths are missing or genders are unspecified.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from app.kinship.terminology import resolve_term


@dataclass(frozen=True)
class PersonInput:
    id: str
    full_name: str
    gender: str = "unspecified"
    override_label: str | None = None


@dataclass(frozen=True)
class EdgeInput:
    from_id: str
    to_id: str
    relation_type: str  # "parent" (from is parent of to) | "spouse" | "sibling"


@dataclass(frozen=True)
class KinshipResult:
    from_relative_id: str
    to_relative_id: str
    english_label: str
    indian_label: str | None
    side: str
    confidence: str  # exact | partial | ambiguous | override | unknown
    path_steps: list[str]
    path_names: list[str]
    explanation: str
    override_label: str | None = None


STEP_WORDS = {
    "U": "parent",
    "D": "child",
    "B": "sibling",
    "S": "spouse",
}

STEP_PRIORITY = {"U": 0, "D": 1, "B": 2, "S": 3}


def _build_adjacency(
    people: dict[str, PersonInput],
    edges: list[EdgeInput],
) -> dict[str, list[tuple[str, str]]]:
    adj: dict[str, set[tuple[str, str]]] = {pid: set() for pid in people}
    parents_of: dict[str, set[str]] = {pid: set() for pid in people}
    children_of: dict[str, set[str]] = {pid: set() for pid in people}

    for edge in edges:
        if edge.from_id not in people or edge.to_id not in people:
            continue
        if edge.from_id == edge.to_id:
            continue
        if edge.relation_type == "parent":
            adj[edge.from_id].add((edge.to_id, "D"))
            adj[edge.to_id].add((edge.from_id, "U"))
            parents_of[edge.to_id].add(edge.from_id)
            children_of[edge.from_id].add(edge.to_id)
        elif edge.relation_type == "spouse":
            adj[edge.from_id].add((edge.to_id, "S"))
            adj[edge.to_id].add((edge.from_id, "S"))
        elif edge.relation_type == "sibling":
            adj[edge.from_id].add((edge.to_id, "B"))
            adj[edge.to_id].add((edge.from_id, "B"))

    # Infer implicit sibling edges between children sharing a common parent.
    for _parent, children in children_of.items():
        if len(children) > 1:
            child_list = list(children)
            for i in range(len(child_list)):
                for j in range(i + 1, len(child_list)):
                    a, b = child_list[i], child_list[j]
                    adj[a].add((b, "B"))
                    adj[b].add((a, "B"))

    # Sort deterministically so BFS results never depend on input edge ordering.
    return {
        pid: sorted(neighbors, key=lambda pair: (STEP_PRIORITY.get(pair[1], 9), pair[0]))
        for pid, neighbors in adj.items()
    }


def _canonicalize_steps(raw_steps: list[str], raw_nodes: list[str]) -> tuple[list[str], list[str]]:
    """Collapse redundant step pairs like U->D into B when they describe a sibling hop."""
    steps = list(raw_steps)
    nodes = list(raw_nodes)
    i = 0
    while i < len(steps) - 1:
        if steps[i] == "U" and steps[i + 1] == "D":
            # Parent -> child of the same parent is a sibling hop.
            steps[i : i + 2] = ["B"]
            nodes[i + 1 : i + 2] = []
            continue
        i += 1
    return steps, nodes


def derive_kinship(
    people_list: list[PersonInput],
    edges: list[EdgeInput],
    from_id: str,
    to_id: str,
) -> KinshipResult:
    """Derive deterministic kinship label between two people."""
    people = {p.id: p for p in people_list}
    if from_id not in people or to_id not in people:
        return KinshipResult(
            from_relative_id=from_id,
            to_relative_id=to_id,
            english_label="Relationship unknown",
            indian_label=None,
            side="unknown",
            confidence="unknown",
            path_steps=[],
            path_names=[],
            explanation="One or both people are missing from this family space.",
        )

    target = people[to_id]
    override = target.override_label.strip() if target.override_label else None

    if from_id == to_id:
        return KinshipResult(
            from_relative_id=from_id,
            to_relative_id=to_id,
            english_label=override or "Self",
            indian_label="Aap / Self",
            side="direct",
            confidence="override" if override else "exact",
            path_steps=[],
            path_names=[target.full_name],
            explanation="This is your own profile in the family tree.",
            override_label=override,
        )

    # Track edge-type conflicts between any pair of relatives (e.g. parent + spouse).
    pair_types: dict[frozenset[str], set[str]] = {}
    parents_of: dict[str, set[str]] = {pid: set() for pid in people}
    children_of: dict[str, set[str]] = {pid: set() for pid in people}
    for e in edges:
        if e.from_id not in people or e.to_id not in people or e.from_id == e.to_id:
            continue
        key = frozenset((e.from_id, e.to_id))
        pair_types.setdefault(key, set()).add(e.relation_type)
        if e.relation_type == "parent":
            parents_of[e.to_id].add(e.from_id)
            children_of[e.from_id].add(e.to_id)

    adj = _build_adjacency(people, edges)

    # Prefer shorter canonical paths; break ties by preferring fewer 'S' hops
    # (blood-line path before marriage path when equal length).
    queue: deque[tuple[str, list[str], list[str]]] = deque([(from_id, [], [from_id])])
    best_dist: dict[str, int] = {from_id: 0}
    candidates: list[tuple[list[str], list[str]]] = []

    while queue:
        node, steps, nodes = queue.popleft()
        if len(steps) > 8:
            continue
        if candidates and len(steps) > len(candidates[0][0]):
            continue
        if node == to_id:
            candidates.append((steps, nodes))
            continue
        for nxt, step in adj.get(node, []):
            if nxt in nodes:
                continue
            new_len = len(steps) + 1
            if nxt in best_dist and best_dist[nxt] < new_len:
                continue
            best_dist[nxt] = new_len
            queue.append((nxt, steps + [step], nodes + [nxt]))

    if not candidates:
        return KinshipResult(
            from_relative_id=from_id,
            to_relative_id=to_id,
            english_label=override or "Relationship not connected yet",
            indian_label=None,
            side="unknown",
            confidence="override" if override else "unknown",
            path_steps=[],
            path_names=[people[from_id].full_name, target.full_name],
            explanation=(
                "No relationship path connects these two people yet. "
                "Add parent, sibling, or spouse connections in the family tree."
            ),
            override_label=override,
        )

    def _score(item: tuple[list[str], list[str]]) -> tuple[int, int, int]:
        raw_steps, raw_nodes = item
        c_steps, _ = _canonicalize_steps(raw_steps, raw_nodes)
        # Prefer shorter canonical path, direct sibling 'B' over U->D, and fewer spouse edges.
        return (len(c_steps), sum(1 for s in c_steps if s == "S"), sum(1 for s in raw_steps if s == "D"))

    chosen_raw_steps, chosen_raw_nodes = min(candidates, key=_score)
    steps, nodes = _canonicalize_steps(chosen_raw_steps, chosen_raw_nodes)

    path_genders = tuple(people[nid].gender for nid in nodes[1:])
    path_names = [people[nid].full_name for nid in nodes]
    term = resolve_term(tuple(steps), path_genders)

    human_chain = " → ".join(
        f"{path_names[idx + 1]} ({STEP_WORDS.get(st, st)})" for idx, st in enumerate(steps)
    )
    explanation = f"Path from {people[from_id].full_name}: {human_chain}."
    english_label = term.english
    indian_label = term.indian
    confidence = term.confidence

    # Detect half-siblings explicitly when both siblings have 2 recorded parents
    # and share exactly 1 of them.
    if steps == ["B"]:
        pa = parents_of.get(from_id, set())
        pb = parents_of.get(to_id, set())
        shared = pa & pb
        if len(shared) == 1 and len(pa) >= 2 and len(pb) >= 2:
            if target.gender == "male":
                english_label = "Half-Brother"
            elif target.gender == "female":
                english_label = "Half-Sister"
            else:
                english_label = "Half-Sibling"
            confidence = "partial"
            explanation += " They share one recorded parent and have distinct second parents."

    # Detect conflicting relationship edges on any hop along the chosen path.
    has_conflict = False
    for idx in range(len(nodes) - 1):
        etypes = pair_types.get(frozenset((nodes[idx], nodes[idx + 1])), set())
        if len(etypes) > 1:
            has_conflict = True
            break
    if has_conflict:
        confidence = "ambiguous"
        explanation += " Conflicting relationship edges exist along this path; please review connections in the tree."

    if term.confidence == "ambiguous" and not has_conflict:
        explanation += " Add gender or clearer parent links for a more exact label."

    # Check if there are genuinely conflicting distinct canonical step shapes of equal length.
    distinct_shapes = {tuple(_canonicalize_steps(s, n)[0]) for s, n in candidates}
    if len(distinct_shapes) > 1 and confidence == "exact":
        confidence = "partial"
        explanation += " Multiple valid paths exist; showing the most direct one."

    if override:
        return KinshipResult(
            from_relative_id=from_id,
            to_relative_id=to_id,
            english_label=override,
            indian_label=indian_label,
            side=term.side,
            confidence="override",
            path_steps=steps,
            path_names=path_names,
            explanation=f"User override applied. Derived path: {english_label}. {explanation}",
            override_label=override,
        )

    return KinshipResult(
        from_relative_id=from_id,
        to_relative_id=to_id,
        english_label=english_label,
        indian_label=indian_label,
        side=term.side,
        confidence=confidence,
        path_steps=steps,
        path_names=path_names,
        explanation=explanation,
        override_label=None,
    )


def compute_generations(
    people_list: list[PersonInput],
    edges: list[EdgeInput],
    self_id: str | None,
) -> dict[str, int]:
    """Assign vertical generation numbers for family tree layout.

    Self = 0, parents = -1, grandparents = -2, children = +1, siblings/spouses = same.
    """
    people = {p.id: p for p in people_list}
    if not people:
        return {}
    # Track edge-type conflicts between any pair of relatives (e.g. parent + spouse).
    pair_types: dict[frozenset[str], set[str]] = {}
    parents_of: dict[str, set[str]] = {pid: set() for pid in people}
    children_of: dict[str, set[str]] = {pid: set() for pid in people}
    for e in edges:
        if e.from_id not in people or e.to_id not in people or e.from_id == e.to_id:
            continue
        key = frozenset((e.from_id, e.to_id))
        pair_types.setdefault(key, set()).add(e.relation_type)
        if e.relation_type == "parent":
            parents_of[e.to_id].add(e.from_id)
            children_of[e.from_id].add(e.to_id)

    adj = _build_adjacency(people, edges)
    gen: dict[str, int] = {}

    delta_map = {"U": -1, "D": 1, "B": 0, "S": 0}
    seeds = [self_id] if self_id and self_id in people else []
    seeds.extend(pid for pid in sorted(people) if pid not in seeds)

    for seed in seeds:
        if seed in gen:
            continue
        gen[seed] = 0
        q: deque[str] = deque([seed])
        while q:
            cur = q.popleft()
            for nxt, step in adj.get(cur, []):
                if nxt not in gen:
                    gen[nxt] = gen[cur] + delta_map.get(step, 0)
                    q.append(nxt)

    # Normalize so the minimum generation is 0 (top row = oldest generation).
    min_gen = min(gen.values())
    return {pid: val - min_gen for pid, val in gen.items()}
