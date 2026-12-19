"""Count and index the face choices of an angular schedule."""

import sys
from collections import Counter
from itertools import product
from math import prod

from ring import FIRST, HERE, START, Ring, near

sys.path.insert(0, str(HERE.parent / "ports"))
from boards import decode, reach, read


def parts(ground, requirements):
    need = {r for r in requirements if not any(s < r for s in requirements)}
    rest = set(ground)
    while rest:
        block = {min(rest)}
        while True:
            new = block.union(*(r for r in need if r & block))
            if new == block:
                break
            block = new
        keys = tuple(sorted(block))
        codes = sorted(
            sum(1 << i for i, p in enumerate(keys) if p in r) for r in need if r & block
        )
        assert all(codes)
        masks = tuple(m for m in range(1 << len(keys)) if all(m & r for r in codes))
        yield keys, masks
        rest -= block


def selected(keys, mask):
    return {p for j, p in enumerate(keys) if mask >> j & 1}


class Schedule:
    def __init__(self, ring, D):
        self.times = D
        self.d = max(D.values()) + 17
        self.missing = ring.E - D.keys()
        ring.check_routes(D)
        M = {}
        for f, neighbors in ring.bridge.items():
            levels = [D[q] for q in neighbors if q in D]
            if levels and min(levels) < self.d - 17 and max(levels) - min(levels) <= 2:
                M[f] = min(levels) + 1
        self.faces = M
        need = {
            frozenset(f for f in near(q) if M.get(f) == r - 1)
            for q, r in D.items()
            if q != START
        }
        assert all(need)
        self.blocks = tuple(parts(M, need))
        self.size = prod(len(masks) for _, masks in self.blocks)

    def distribution(self):
        # Include the origin and the first step. The four fixed ports are excluded.
        a = Counter({len(self.times) - 4 + 2: 1})
        for _, masks in self.blocks:
            b = Counter()
            for j, n in a.items():
                for m in masks:
                    b[j + m.bit_count()] += n
            a = b
        assert sum(a.values()) == self.size
        return a


class Book:
    def __init__(self, c):
        self.c = c
        self.ring = Ring(c)
        rows = sorted(
            self.ring.schedules(),
            key=lambda D: (max(D.values()), tuple(sorted(D.items()))),
        )
        assert len({frozenset(D.items()) for D in rows}) == len(rows)
        self.plans = []
        self.size = 0
        for D in rows:
            plan = Schedule(self.ring, D)
            self.size += plan.size
            self.plans.append(plan)
        self.split()
        d, bits = read()[c, 15]
        dist = reach(c, decode(c, bits))
        self.tail = {q: v - d for q, v in dist.items() if v > d - 17}
        assert all(self.tail[q] == 0 for q in self.ring.T)
        assert all(
            q not in self.ring.B and not near(q) & self.ring.B for q in self.tail
        )
        assert not any(near(f) & self.tail.keys() for f in self.ring.bridge)

    def split(self):
        shared = set.intersection(*(set(p.blocks) for p in self.plans))
        fixed = set.intersection(*(set(p.times) for p in self.plans))
        self.fixed = fixed | {FIRST}
        self.common = []
        for keys, masks in sorted(shared):
            if len(masks) == 1:
                self.fixed |= selected(keys, masks[0])
            else:
                assert (len(keys), masks) in [(2, (1, 2, 3)), (1, (0, 1))]
                self.common.append((keys, masks))
        self.unit = prod(len(masks) for _, masks in self.common)
        self.keys = sorted(
            set().union(
                *(set(p.times) - fixed for p in self.plans),
                *(set(keys) for p in self.plans for keys, _ in set(p.blocks) - shared),
            )
        )
        assert not (set(self.keys) & self.fixed)
        assert self.fixed.isdisjoint(q for keys, _ in self.common for q in keys)
        assert len(self.keys) == (0 if self.c == 30 else 18)
        self.which = {}
        for j, plan in enumerate(self.plans):
            local = sorted(set(plan.blocks) - shared)
            assert plan.size == self.unit * prod(len(masks) for _, masks in local)
            for choice in product(*(masks for _, masks in local)):
                cells = set(plan.times)
                for (keys, _), mask in zip(local, choice):
                    cells |= selected(keys, mask)
                code = self.code(cells)
                assert code not in self.which
                self.which[code] = j
        self.order = sorted(self.which, key=lambda q: (self.plans[self.which[q]].d, q))
        self.index = {k: j for j, k in enumerate(self.order)}
        assert len(self.order) * self.unit == self.size

    def code(self, cells):
        return sum(1 << i for i, q in enumerate(self.keys) if q in cells)

    def lookup(self, k):
        if not 0 <= k < self.size:
            raise ValueError(f"Use a number from 0 to {self.size - 1}")
        return self.plans[self.which[self.order[k // self.unit]]]

    def prefix(self, k):
        self.lookup(k)
        j, r = divmod(k, self.unit)
        cells = self.fixed | selected(self.keys, self.order[j])
        for keys, masks in self.common:
            r, m = divmod(r, len(masks))
            cells |= selected(keys, masks[m])
        assert not r
        return cells

    def board(self, k):
        return self.prefix(k) | self.tail.keys()

    def rank(self, cells):
        dist = reach(self.c, cells)
        d = max(dist.values())
        assert all(dist.get(p) == d - 17 for p in self.ring.P)
        assert all(dist.get(p) == d for p in self.ring.T)
        prefix = {q for q in cells if dist[q] < d - 17} | self.ring.P
        k = self.index[self.code(prefix)]
        for keys, masks in reversed(self.common):
            code = sum(1 << j for j, q in enumerate(keys) if q in prefix)
            k = k * len(masks) + masks.index(code)
        assert self.prefix(k) == prefix
        assert self.lookup(k).d == d
        return k
