"""All possible distances on a fixed frame with a prescribed last layer.

Each cell has one finite-domain variable. Bit 0 means a wall. A positive
bit d means an open cell at distance d. The origin stays outside the list.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "bloom"))
sys.path.insert(0, str(HERE.parent))
import frame38 as frame
from boards import CAPS, bfs, gallery


def last_layers():
    return {m: [bfs(p)[37] for p, _ in seq] for m, seq in gallery().items()}


CELLS = [
    (i, j)
    for row in frame.ROWS
    for i, j in row
    if i > 2 or j > 2 or (i, j) in {(1, -1), (2, 0)}
]
N = len(CELLS)
assert N == 546 and set(CAPS) == {64, 67, 68, 69}
INDEX = {p: i for i, p in enumerate(CELLS)}
NB = [tuple(INDEX[u] for u in sorted(frame.near(v)) if u in INDEX) for v in CELLS]


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask ^= bit


def initial(goals):
    assert goals and goals <= INDEX.keys() and all(i % 2 for i, j in goals)
    out = []
    for v in CELLS:
        i, j = v
        if v in goals:
            values = {37}
        elif v == (1, -1):
            values = {1}
        elif v in frame.TRUNK - frame.EARLY:
            values = {18}
        elif v in frame.ROOTS:
            values = {20}
        elif v in frame.EARLY:
            values = set(range(i, 18, 2))
        else:
            values = {0} | (set(range(max(i, abs(j)), 37, 2)) - {18})
        out.append(sum(1 << x for x in values))
    return out


def propagate(d, queue):
    """Intersect domains with necessary neighbour and predecessor conditions."""
    while queue:
        v = queue.pop()
        if d[v] <= 2:  # wall, or the one cell touching the origin
            continue
        nbr = NB[v]
        a, union = d[v], 0
        for u in nbr:
            if not d[u] & 1:
                a &= (d[u] << 1) | (d[u] >> 1) | 1
            union |= d[u]
        a &= ((union & ~1) << 1) | 3
        if not a:
            return False
        if a != d[v]:
            d[v] = a
            queue.update(nbr)
        if a & 1:
            continue
        # v must open. If only u can provide its predecessor, u must open
        # one level earlier. For other distances, allow a wall or either step.
        for u in nbr:
            others = 0
            for w in nbr:
                if w != u:
                    others |= d[w]
            free = a & (((others & ~1) << 1) | 3)
            allowed = (a >> 1) | (free << 1) | int(bool(free))
            new = d[u] & allowed
            if not new:
                return False
            if new != d[u]:
                d[u] = new
                queue.update(NB[u])
                queue.add(u)
    return True


def domains(goals):
    """Try one value at a time. Remove only values that force a contradiction."""
    d = initial(goals)
    assert propagate(d, set(range(N)))
    changed = True
    while changed:
        changed = False
        for v in sorted(range(N), key=lambda x: d[x].bit_count()):
            if d[v].bit_count() < 2:
                continue
            mask = 0
            for value in bits(d[v]):
                trial = d[:]
                trial[v] = value
                if propagate(trial, set(NB[v]) | {v}):
                    mask |= value
            if mask != d[v]:
                assert mask
                d[v] = mask
                changed = True
                assert propagate(d, set(NB[v]) | {v})
    return d


def rules(d):
    """Disjunctions of tests (cell, set of allowed values). Drop tautologies."""
    clauses = set()

    def add(*tests):
        row = []
        for v, test in tests:
            allowed = d[v] & test
            if allowed == d[v]:
                return
            if allowed:
                row.append((v, allowed))
        assert len(row) >= 2  # all singletons already propagated
        clauses.add(tuple(sorted(row)))

    for v, dom in enumerate(d):
        if dom <= 2:
            continue
        for a in bits(dom & ~1):
            skip = v, dom ^ a
            for u in NB[v]:
                add(skip, (u, 1 | (a << 1) | (a >> 1)))
            add(skip, *((u, a >> 1) for u in NB[v]))
    return tuple(sorted(clauses))
