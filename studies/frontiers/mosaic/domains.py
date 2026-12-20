"""Factor all completions of seven terminal sets into independent choices."""

import sys
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dew"))
# isort: split
from boards import START, bfs, frame, maps, near, validate

CELLS = sorted(frame(10, 14, 6))
NAMES = "ABCDEFG"


def anchors():
    """Intersect labeled cells that any minimal witness for Z must use."""
    common = {}
    for info, labels in maps():
        assert info[:3] == (10, 14, 6)
        dist, z = validate(info, labels)
        assert len(z) == 64
        forced = START | z | labels.keys()
        for p in labels:
            parents = [q for q in near(p) if dist.get(q) == dist[p] - 1]
            if len(parents) == 1:
                forced.add(parents[0])
        here = {(p, dist[p]) for p in forced}
        common.setdefault(z, here).intersection_update(here)
    assert len(common) == len(NAMES)
    return [(z, dict(s)) for z, s in common.items()]


def possible(fixed, d, late):
    # Distances on optional cells. Empty is always allowed at this stage.
    limit = len(CELLS) if late else d
    domain = {}
    for p in CELLS:
        if p not in fixed:
            required = [fixed[q] for q in near(p) if q in fixed]
            domain[p] = {
                v
                for v in range(1, limit)
                if v != d
                and (v - p[0]) % 2 == 0
                and all(abs(v - t) == 1 for t in required)
            }
    changed = True
    while changed:
        changed = False
        for p, S in domain.items():
            good = {
                t
                for t in S
                if any(
                    fixed.get(q) == t - 1 or t - 1 in domain.get(q, ()) for q in near(p)
                )
            }
            if good != S:
                domain[p] = good
                changed = True
    return {p: s for p, s in domain.items() if s}


def clauses(fixed, domain):
    """Yield (negative atoms, positive atoms), interpreted as a disjunction."""
    atoms = [(p, t) for p, ts in domain.items() for t in ts]
    for a, b in combinations(atoms, 2):
        (p, t), (q, u) = a, b
        if p == q or (q in near(p) and abs(t - u) != 1):
            yield (a, b), ()
    for p, t in atoms + list(fixed.items()):
        if t == 0 or any(fixed.get(q) == t - 1 for q in near(p)):
            continue
        parents = tuple((q, t - 1) for q in near(p) if t - 1 in domain.get(q, ()))
        assert parents
        yield (() if p in fixed else ((p, t),)), parents


def components(domain, rules):
    graph = {p: set() for p in domain}
    for neg, pos in rules:
        cells = {p for p, _ in neg + pos}
        for p in cells:
            graph[p].update(cells)
    left = set(graph)
    while left:
        todo = [min(left)]
        group = set(todo)
        for p in todo:
            todo.extend(graph[p] - group)
            group.update(graph[p])
        left -= group
        # The first position in CELLS will be the high bit of a local mask.
        yield (
            tuple(sorted(group, reverse=True)),
            [(neg, pos) for neg, pos in rules if (neg + pos)[0][0] in group],
        )


def column(n, i):
    """Bit m is set iff bit i of assignment m is set."""
    run = 1 << i
    if i < 3:
        return ((1 << (1 << n)) - 1) // ((1 << run) + 1) << run
    return int.from_bytes(
        (b"\0" * (run // 8) + b"\xff" * (run // 8)) * (1 << (n - i - 1)), "little"
    )


def accepted(group, domain, rules):
    # One Boolean variable per (cell, distance), first one per cell, then extras.
    atoms = [(p, min(domain[p])) for p in group]
    atoms.extend((p, t) for p in group for t in sorted(domain[p])[1:])
    n = len(atoms)
    assert n <= 21
    flags = {a: column(n, i) for i, a in enumerate(atoms)}
    table = (1 << (1 << n)) - 1
    for neg, pos in rules:
        clause = 0
        for a in neg:
            clause |= ~flags[a]
        for a in pos:
            clause |= flags[a]
        table &= clause
    count = table.bit_count()
    # Project to occupied cells. When an extra label is selected, the cell's
    # first bit must be unset. Shift the top half to turn that first bit on.
    for i in range(n - 1, len(group) - 1, -1):
        cut = 1 << i
        j = group.index(atoms[i][0])
        table = (table & ((1 << cut) - 1)) | ((table >> cut) << (1 << j))
    assert table.bit_count() == count > 0 and table.bit_length() <= 1 << len(group)
    return table


def factors(z, fixed, late):
    d = fixed[next(iter(z))]
    assert {p for p, t in fixed.items() if t == d} == z
    assert all(
        abs(fixed[p] - fixed[q]) == 1 for p in fixed for q in near(p) if q in fixed
    )
    dom = possible(fixed, d, late)
    assert all(max(s) <= d + 2 for s in dom.values())
    rules = list(clauses(fixed, dom))
    chunks = [(g, accepted(g, dom, r)) for g, r in components(dom, rules)]
    assert {p for g, _ in chunks for p in g} == dom.keys()
    return chunks


def check_board(board, targets, late):
    distances = bfs(board)
    assert distances.keys() == board and START <= board <= set(CELLS)
    assert len(targets) == 64
    d = distances[next(iter(targets))]
    assert d in (21, 23)
    assert {p for p, t in distances.items() if t == d} == targets
    assert late or d == max(distances.values())
    return d
