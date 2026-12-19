"""Describe the claimed layers, then compute them independently from the two bounds."""

import sys
from collections import Counter
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in ("nectar", "ports")]

from circuit import parts, simplify
from grid import FIRST, START, frame, pairs, ports
from paths import bits
from reduce import prune, rules

TRIALS = ((30, 55, 272, 56), (32, 53, 281, 120), (32, 55, 281, 240))


def swap(c):
    a = {(3, c - 17), (3, c - 9), (5, c - 17), (7, c - 19)}
    b = {(3, c - 21), (3, c - 13), (5, c - 13), (7, c - 11)}
    return a, b


@cache
def claim():
    z = {}
    for (c, word, d), group in pairs().items():
        lose, gain = swap(c)
        for moved, (targets, _) in group.items():
            assert lose <= targets and targets.isdisjoint(gain)
            z[c, word, moved, d] = targets
            if c == 32 or word[1] == "1":
                z[c, word + "T", moved, d] = (targets - lose) | gain
    assert len(z) == 416 and len(set(z.values())) == 296
    return z


def group(c, d=None):
    return {
        z
        for (f, word, moved, t), z in claim().items()
        if c == f and (d is None or d == t)
    }


def bounds(c):
    sets = group(c)
    return frozenset.intersection(*sets), frozenset.union(*sets)


def domains(c, d):
    required, possible = bounds(c)
    g = frame(c)
    masks = []
    for p in g.cells:
        if p == FIRST:
            m = 2
        elif p == START:
            m = 4
        elif p in required:
            m = 1 << d
        elif p in ports(c):
            m = 1 << (d - 17)
        else:
            first = max(p[0], abs(p[1]))
            m = 1 | sum(
                1 << k for k in range(first, d + int(p in possible), 2) if k != d - 17
            )
        masks.append(m)
    out = prune(g, masks)
    assert out
    return g, out, rules(g, out)


def best(g, masks, clauses, d):
    # Each recursive answer holds the score and *all* distinct maximizing sets.
    # No board counts here. Equivalent projections may occur on several branches.
    @cache
    def component(labels, tests):
        if not tests:
            ((v, a),) = labels
            return (1, {1 << v}) if a & (1 << d) else (0, {0})
        grade = Counter()
        for row in tests:
            for v, t in row:
                grade[v] += 60 // len(row)
        v, m = max(labels, key=lambda p: (grade[p[0]], -p[1].bit_count()))
        n = -1
        out = set()
        for b in bits(m):
            sub = dict(labels)
            sub[v] = b
            remaining = simplify(sub, tests)
            if remaining is None:
                continue
            z, more = join(sub, remaining)
            if z > n:
                n, out = z, set()
            if z == n:
                out |= more
        return n, out

    def join(labels, tests, log=None):
        n = 0
        out = {0}
        for a, b in parts(labels, tests):
            z, more = component(a, b)
            if z < 0:
                return -1, set()
            n += z
            if z:
                if log is not None:
                    log.append((len(a), len(b), z, len(more)))
                out = {u | v for u in out for v in more}
        return n, out

    fixed = sum(1 << j for j, a in enumerate(masks) if a == 1 << d)
    free = {i: a for i, a in enumerate(masks) if a.bit_count() > 1}
    log = []
    n, more = join(free, clauses, log)
    component.cache_clear()
    assert n > 0 and n == sum(q for _, _, q, _ in log)
    found = {
        frozenset(p for i, p in enumerate(g.cells) if (key | fixed) >> i & 1)
        for key in more
    }
    assert len(found) == len(more)
    return fixed.bit_count(), log, found


def derive():
    ring = {}
    for line in (HERE.parent / "dial" / "ring.txt").read_text().splitlines():
        width, kind, *cells = line.split()
        if kind == "marks":
            ring[int(width)] = {tuple(map(int, p.split(","))) for p in cells}
    for c, d, n, num in TRIALS:
        assert len(ring[c]) == c and ring[c] <= bounds(c)[0]
        g, m, rows = domains(c, d)
        fixed, log, sol = best(g, m, rows, d)
        assert sol == group(c, d) and len(sol) == num and all(len(s) == n for s in sol)
        print("layers", c, d, fixed, log, len(sol), flush=True)
    assert group(32, 53) < group(32, 55)
    assert group(32) == group(32, 55)
