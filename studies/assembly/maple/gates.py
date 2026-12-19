"""Exact projection of two prescribed target sets onto eleven cells.

Paths are enumerated in a necessary graph. Full BFS supplies sufficiency.
"""

import sys
from collections import Counter, defaultdict, deque
from itertools import pairwise, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHIFT = HERE.parent / "shift"
sys.path.insert(0, str(SHIFT))

from tiles import bfs, decode, measure

if not __debug__:
    raise RuntimeError("Run without -O")

SWITCHES = (
    (17, -1),
    (17, 1),
    (18, 0),
    (18, 2),
    (19, -1),
    (19, 1),
    (19, 3),
    (20, 0),
    (20, 2),
    (21, -1),
    (21, 3),
)
A, L, R = (16, 0), (20, -2), (20, 4)
CORE = set(SWITCHES) | {A, L, R}
BASE = 94
SLOW = 998
TOTAL = 1 << len(SWITCHES)


def leaves():
    lines = (HERE / "pack.txt").read_text().splitlines()[2:]
    return [line for line in lines if not line.endswith(" +")]


def examples():
    out = {}
    for row in leaves():
        (w, b, c, d, _, _), f = measure(row)
        if f in (272, 281):
            assert (w, b, c) == (42, 30, 30 + 2 * (f == 281))
            assert (f, d) not in out
            out[f, d] = decode(row)
    assert set(out) == {(281, 53), (281, 55), (272, 55)}
    return out


def mask(cells):
    return sum(1 << j for j, p in enumerate(SWITCHES) if p in cells)


def apply(cells, word):
    selected = {p for j, p in enumerate(SWITCHES) if (word >> j) & 1}
    return (cells - set(SWITCHES)) | selected


def targets(board, depth):
    dist = bfs(*board)
    assert max(dist.values()) == depth
    return {p for p, d in dist.items() if d == depth}


def entries(b, c, goals):
    # Keep the physical frame and target positions. Translate the entrance by (0,j).
    return [
        j
        for j in range(2 - b, c, 2)
        if not any(
            (x == 1 and y <= j + 2) or (x == 3 and abs(j - y) == 1) for x, y in goals
        )
    ]


def neighbors(p):
    x, y = p
    return {(x + i, y + j) for i, j in product((-1, 1), repeat=2)}


def grid(w, b, c):
    corners = {
        (x, y)
        for x in range(2, w, 2)
        for y in range(2 - b, c, 2)
        if x > 2 or y == 0 or y > 2
    }
    edges = {
        (x, y): neighbors((x, y)) & corners
        for x in range(1, w, 2)
        for y in range(1 - b, c, 2)
        if x > 1 or y > 2
    }
    adjacent = {v: neighbors(v) & edges.keys() for v in corners}
    return edges, adjacent


def enumerate_routes(board, goals):
    w, b, c, _ = board
    assert entries(b, c, goals) == [0]
    faces, touch = grid(w, b, c)
    high = {p for p in touch if touch[p].isdisjoint(goals)}
    source = (2, 0)
    assert source in high
    # For each possible step list the sets of other corners on its possible faces.
    transitions = {}
    for u in high:
        choices = defaultdict(list)
        for face in touch[u]:
            for v in faces[face] - {u}:
                choices[v].append(faces[face] - {u, v})
        transitions[u] = choices
    paths = {p: defaultdict(list) for p in goals}

    def visit(path, occupied, constraints):
        # Occupied path corners have distinct times. Every edge still needs
        # some intermediate face with no third corner on this path.
        for v, options in transitions[path[-1]].items():
            if v in occupied:
                continue
            new = [cells for cells in options if not cells & occupied]
            if not new:
                continue
            remaining = [
                [cells for cells in opts if v not in cells] for opts in constraints
            ]
            if not all(remaining):
                continue
            extended = path + (v,)
            if v in high:
                visit(extended, occupied | {v}, remaining + [new])
            else:
                for end in touch[v] & goals:
                    paths[end][len(extended)].append(extended)

    visit((source,), {source}, [])
    return high, paths, faces, touch


def compatible(pa, pb, faces, touch):
    # Index t corresponds to distance 2(t+1).
    at = {p: t for t, p in enumerate(pa)}
    for t, p in enumerate(pb):
        if p in at and at[p] != t:
            return False
        at[p] = t
    for path in (pa, pb):
        for t, (u, v) in enumerate(pairwise(path)):
            if not any(
                all(p not in at or t <= at[p] <= t + 1 for p in faces[f])
                for f in touch[u] & touch[v]
            ):
                return False
    return True


def local_prefix(path, gate, touch):
    # If a gate is on this path it can be reached from A inside the 14 cells.
    i, j = path.index(A), path.index(gate)
    assert i == 7 and i < j
    for u, v in zip(path[i:j], path[i + 1 : j + 1]):
        assert u in CORE and v in CORE and touch[u] & touch[v] <= CORE
    return 2 * (j + 1)


def maximal(k, goals, high, paths, faces, touch):
    """Can a further position be reached at time 2k+1?"""
    allowed = {
        z: [
            seq
            for seq in paths[z][k]
            if all(g not in seq or seq.index(g) == k - 17 for g in (L, R))
        ]
        for z in goals
    }
    fixed = {}

    def possible(seq):
        for t, v in enumerate(seq, 1):
            if v in fixed and fixed[v] != t:
                return False
        for t, (a, b) in enumerate(pairwise(seq), 1):
            if not any(
                all(t <= fixed.get(x, t) <= t + 1 for x in faces[f])
                for f in touch[a] & touch[b]
            ):
                return False
        return True

    while True:
        before = len(fixed)
        for opts in allowed.values():
            assert opts
            for t, v in set.intersection(*(set(enumerate(p, 1)) for p in opts)):
                assert fixed.setdefault(v, t) == t
        if before == len(fixed):
            break
        for z in goals:
            allowed[z] = [p for p in allowed[z] if possible(p)]

    assert fixed[2, 0] == 1
    extras = []
    for z, last in sorted(faces.items()):
        if z in goals or any(fixed.get(v, k) < k for v in last):
            continue
        # Trace backwards from all possible final corners. Stop each branch
        # at the first fixed corner, bounding a simple suffix by its size.
        reach = set(last)
        frontier = reach - fixed.keys()
        while frontier:
            frontier = {
                v for u in frontier for f in touch[u] for v in faces[f] & high
            } - reach
            reach |= frontier
            frontier -= fixed.keys()
        sources = reach & fixed.keys()
        if not sources:
            extras.append((z, None))
            continue
        free = (reach & high) - fixed.keys()
        upper = 2 * (max(fixed[v] for v in sources) + len(free) + 1) + 1
        assert upper < 2 * k + 1
        extras.append((z, upper))
    print("fixed", len(fixed), "extra", extras)


def force(board, goals):
    high, paths, faces, touch = enumerate_routes(board, goals)
    size = len(goals)
    common = set.intersection(*(set(by_length) for by_length in paths.values()))
    print(
        "targets",
        size,
        "high",
        len(high),
        "common",
        *(2 * k + 1 for k in sorted(common)),
    )
    assert common == ({26, 27, 28} if size == 281 else {27, 28})

    def conflict(x, y, gate_time=None):
        k = 28 if gate_time is None else 27

        def options(point):
            return [
                p
                for p in paths[point][k]
                if gate_time is None or 2 * (p.index(L) + 1) == gate_time
            ]

        u, v = options(x), options(y)
        assert u and v
        assert not any(compatible(a, b, faces, touch) for a, b in product(u, v))
        print("conflict", 2 * k + 1, x, y, len(u), len(v))

    conflict((11, -3), (17, 9) if size == 281 else (13, 11))
    common.remove(28)
    for k in sorted(common):
        arm = {}
        for gate in (L, R):
            branch = {
                p
                for p, routes in paths.items()
                if all(gate in seq for seq in routes[k])
            }
            arm[gate] = branch
            # Every target in this branch has a shortest path. Their gate
            # times have to agree even if the rest of these paths differ.
            times = set.intersection(
                *({2 * (seq.index(gate) + 1) for seq in paths[p][k]} for p in branch)
            )
            if k == 27 and gate == L:
                assert times == {20, 22}
                assert {(11, -3), (25, -11)} <= branch
                conflict((11, -3), (25, -11), 20)
                times.remove(20)
            assert times == {2 * k - 32}
            for p in branch:
                for seq in paths[p][k]:
                    if 2 * (seq.index(gate) + 1) in times:
                        assert local_prefix(seq, gate, touch) in times
        assert arm[L].isdisjoint(arm[R]) and arm[L] | arm[R] == goals
        assert len(arm[L]) == 131
        maximal(k, goals, high, paths, faces, touch)
        print(
            "distance",
            2 * k + 1,
            "gates",
            16,
            2 * k - 32,
            2 * k - 32,
            "targets",
            len(arm[L]),
            len(arm[R]),
        )


def local(word):
    cells = apply(CORE, word)
    d = {A: 0}
    todo = deque([A])
    while todo:
        p = todo.popleft()
        for q in neighbors(p) & cells:
            if q not in d:
                d[q] = d[p] + 1
                todo.append(q)
    if d.get(L) == d.get(R) == 6:
        assert d[19, 1] == 3
    return d.get(L), d.get(R)


def project(board, goals):
    w, b, c, cells = board
    allowed = defaultdict(list)
    for word in range(TOTAL):
        x, y = local(word)
        if x != y or x not in (4, 6):
            continue
        if len(goals) == 272:
            # (17,3) is a target. An open (18,2) next to a short path
            # would reach that target too early.
            if x != 6:
                continue
            assert word & (1 << 5)
            if (word >> 3) & 1:
                continue
        depth = x + 49
        candidate = apply(cells, word)
        assert targets((w, b, c, candidate), depth) == goals
        allowed[depth].append(word)
    sizes = {d: len(t) for d, t in allowed.items()}
    print("masks", len(goals), sorted(sizes.items()))
    if len(goals) == 272:
        assert (17, 3) in goals and sizes == {55: 9}
        return allowed
    assert sizes == {53: 64, 55: 22}
    distances = Counter(
        (a ^ b).bit_count() for a, b in product(allowed[53], allowed[55])
    )
    assert min(distances) == 2 and distances[2] == 14
    cost = min((BASE ^ w).bit_count() for w in allowed[55])
    best = [w for w in allowed[55] if (BASE ^ w).bit_count() == cost]
    print(
        "switch", sorted(distances.items()), "from", BASE, "cost", cost, "best", *best
    )
    assert (cost, best) == (6, [749, 998, 1466])
    return allowed


def verify():
    tiles = examples()
    original = tiles[281, 53]
    assert mask(original[3]) == BASE
    assert apply(original[3], SLOW) == tiles[281, 55][3]
    for size, depth in [(281, 53), (272, 55)]:
        board = tiles[size, depth]
        goals = targets(board, depth)
        assert len(goals) == size
        force(board, goals)
        project(board, goals)


if __name__ == "__main__":
    verify()
