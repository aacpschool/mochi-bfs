"""Generate all cases and compare the clipped and extended counts."""

from collections import Counter
from dataclasses import dataclass

from circuit import Builder, CounterTable
from grid import frame, pairs, ports
from paths import extend, routes
from reduce import clean, prune, rules


@dataclass
class Case:
    c: int
    name: str
    moved: int
    d: int
    goals: frozenset
    example: set
    stop: list
    whole: list

    def key(self):
        return self.c, self.name, self.moved, self.d


def cases(log, only=None):
    expected = pairs()
    groups = {}
    for (c, name, d), items in sorted(expected.items()):
        if only and (c, name) != only:
            continue
        for moved, (z, _) in sorted(items.items()):
            key = c, name, moved
            assert groups.setdefault(key, z) == z
    assert groups and len(groups) == len(set(groups.values()))
    for (c, name, moved), z in groups.items():
        g = frame(c)
        tested = []
        valid = []
        for d, options, work in routes(g, z):
            tested.append(d)
            base = prune(g, options)
            if base is None:
                continue
            # No additional target and no extra vertex at the four exits.
            for r, target in ((d, z), (d - 17, ports(c))):
                assert {q for q, m in zip(g.cells, base) if m & (1 << r)} == target
                assert all(base[g.index[q]] == 1 << r for q in target)
            assert (c, name, d) in expected
            physical = expected[c, name, d][moved][1]
            dist = g.walk(physical)
            assert max(dist.values()) == d
            assert all(m & (1 << dist.get(q, 0)) for q, m in zip(g.cells, base))
            whole = extend(g, z, d, base)
            assert clean(g, whole, set(range(len(whole))))
            assert [v & ((1 << (d + 1)) - 1) for v in whole] == base
            valid.append(d)
            yield Case(c, name, moved, d, z, physical, base, whole)
        assert valid == sorted(r for x, y, r in expected if c == x and name == y)
        log.append((c, name, moved, work, *tested))
    if not only:
        assert len(log) == 162 and sum(len(row) - 4 for row in log) == 384


def build(instances):
    solver = Builder()
    roots = {}
    for case in instances:
        g = frame(case.c)
        roots[case.key()] = solver.compile(g, case.d, case.whole, rules(g, case.whole))
    return solver.pack(roots)


def stopped(case):
    g = frame(case.c)
    builder = Builder()
    root = builder.compile(g, case.d, case.stop, rules(g, case.stop))
    data, ids = builder.pack({0: root})
    return CounterTable(data).polynomial(ids[0], 0)


def stats(p):
    lo, hi = min(p), max(p)
    assert len(p) == hi - lo + 1
    assert all(p[i] ** 2 > p[i - 1] * p[i + 1] for i in range(lo + 1, hi))
    top = max(p, key=p.get)
    assert sum(t == p[top] for t in p.values()) == 1
    return lo, hi, top


def validate_counts(items, nodes, roots):
    counter = CounterTable(nodes)
    hist = {}
    totals = Counter()
    for case in items:
        k = case.key()
        r = roots[k]
        profile = counter.heights(r)
        a = counter.polynomial(r, 0)
        b = counter.polynomial(r, 7)
        assert a == stopped(case)
        assert all(profile) and len(profile) in (2, 3, 5)
        assert (len(profile) == 5) == (case.c == 32 and case.name[2] == "1")
        if case.c == 30:
            assert len(profile) <= 3
        stats(a)
        stats(b)
        hist[k] = profile, a, b
        totals[case.c, case.moved, case.d, len(profile) - 1] += 1
    assert len(hist) == len(roots)
    return hist, totals
