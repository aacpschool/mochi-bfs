"""Verify the local reflection and the exact multiplicity after the scoring step."""

from collections import Counter
from itertools import groupby
from math import prod

from circuit import parts
from grid import frame
from paths import bits
from reduce import rules

WALL = -100


def reflect(p):
    i, j = p
    return i, -30 - j


def description(case, extended):
    g = frame(case.c)
    masks = case.whole if extended else case.stop

    def relative(m):
        return tuple(WALL if b == 1 else b.bit_length() - 1 - case.d for b in bits(m))

    domains = {p: relative(m) for p, m in zip(g.cells, masks)}
    clauses = {
        tuple((g.cells[i], relative(a)) for i, a in row) for row in rules(g, masks)
    }
    return domains, clauses


def restrict(spec, S):
    domains, clauses = spec
    assert S <= domains.keys()
    for row in clauses:
        assert len({p in S for p, test in row}) == 1
    return {p: domains[p] for p in sorted(S)}, {r for r in clauses if r[0][0] in S}


def patch(a, b):
    # Start with all the differences and close under shared clauses.
    x, u = a
    y, v = b
    inside = {p for p in x if x[p] != y[p]} | {p for row in u ^ v for p, t in row}
    while True:
        more = {p for row in u | v if any(q in inside for q, t in row) for p, t in row}
        if not more - inside:
            return inside
        inside |= more


def multiply(a, b):
    out = Counter()
    for i, n in a.items():
        for j, m in b.items():
            out[i + j] += n * m
    return out


def brute(group, clauses):
    # No distance solver here. Check each clause as soon as all its cells are set.
    choices = dict(group)
    remaining = set(choices)
    order = []
    todo = list(clauses)
    while remaining:

        def priority(v, todo=todo):
            return sum(
                1 / len({p for p, _ in r} & remaining)
                for r in todo
                if any(p == v for p, t in r)
            )

        p = max(sorted(remaining), key=priority)
        remaining.remove(p)
        finished = [r for r in todo if all(q not in remaining for q, t in r)]
        order.append((p, finished))
        todo = [r for r in todo if r not in finished]
    seen = set()
    answer = Counter()
    mask = {}

    def visit(i):
        if i == len(order):
            opened = frozenset(p for p, t in mask.items() if t != WALL)
            assert opened not in seen
            seen.add(opened)
            answer[len(opened)] += 1
            return
        p, tests = order[i]
        for value in choices[p]:
            mask[p] = value
            if all(any(mask[u] in allowed for u, allowed in row) for row in tests):
                visit(i + 1)
        del mask[p]

    visit(0)
    return answer


def local(spec):
    domains, clauses = spec
    fixed = sum(a != (WALL,) for a in domains.values() if len(a) == 1)
    free = {q: opts for q, opts in domains.items() if len(opts) > 1}
    factors = []
    out = Counter({fixed: 1})
    for group, rows in parts(free, sorted(clauses)):
        p = brute(group, rows)
        factors.append((len(group), sum(p.values())))
        out = multiply(out, p)
    assert sum(out.values()) == prod(y for x, y in factors)
    return sorted(factors), out


def check(items):
    by = {case.key(): case for case in items}
    masks = []
    patches = []
    for extended in (False, True):
        S = None
        for (c, name, moved, d), first in by.items():
            if moved:
                continue
            other = by[c, name, 1, d]
            a, b = description(first, extended), description(other, extended)
            if S is None:
                S = patch(a, b)
                pair = restrict(a, S), restrict(b, S)
            assert (restrict(a, S), restrict(b, S)) == pair
            outside = a[0].keys() - S
            assert restrict(a, outside) == restrict(b, outside)
        assert len(S) == (72 if extended else 48)
        masks.append(S)
        patches.append(pair)
    small, large = masks
    assert small <= large
    (a, u), (b, v) = patches[0]
    assert {reflect(p): t for p, t in a.items()} == b
    assert {tuple(sorted((reflect(p), values) for p, values in row)) for row in u} == v
    assert local((a, u))[1] == local((b, v))[1]
    assert sum(local((a, u))[1].values()) == 41472
    totals = []
    for j, spec in enumerate(patches[1]):
        assert all(max(vals) <= 1 for vals in spec[0].values())
        assert sum(len(a) == 1 and a != (WALL,) for a in spec[0].values()) == 20
        factors, p = local(spec)
        expect = (
            [(1, 2)] * 11
            + [(3, 5), (6, 16)]
            + [[(11, 73), (16, 458)], [(8, 26), (19, 1207)]][j]
        )
        assert factors == expect
        totals.append(p)
    a, b = totals
    assert sum(a.values()) == 5477826560 and sum(b.values()) == 5141626880
    assert set(a) == set(b) == set(range(30, 56))
    assert all(a[t] > b[t] if t >= 32 else a[t] == b[t] for t in a)
    assert sum(a.values()) * 15691 == sum(b.values()) * 16717
    return small, large, patches, totals


def report(small, large, patches, totals):
    for title, s in (("reflection", small), ("extension", large)):
        for i, group in groupby(sorted(s), lambda p: p[0]):
            print(title, i, *(j for _, j in group))
    for title, pair in zip(("stop", "extra"), patches):
        for ix, spec in enumerate(pair):
            factors, p = local(spec)
            print(title, ix, sum(p.values()), factors)
            print("sizes", min(p), max(p), *(p[t] for t in range(min(p), max(p) + 1)))
