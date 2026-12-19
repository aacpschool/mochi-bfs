"""Compute connectivity inside each side, including all 32-old boards."""

from array import array
from collections import defaultdict
from functools import cache
from itertools import combinations, product
from math import prod

from pool import candidates


class Groups:
    def __init__(self, ids):
        self.parent = {i: i for i in ids}
        self.n = len(self.parent)

    def root(self, i):
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def join(self, i, j):
        a, b = self.root(i), self.root(j)
        if a != b:
            self.parent[a] = b
            self.n -= 1


def by_one(atlas, ids, full, pairs):
    """One cell on a fixed layer as in gate. Two always suffice to connect it."""
    z = atlas.z

    @cache
    def pieces(u):
        cuts = z.components(u)
        g = Groups(cuts)
        for a, b in combinations(cuts, 2):
            if g.root(a) != g.root(b) and atlas.block((a,), (b,), 0)[0] <= 2:
                g.join(a, b)
        assert g.n == 1
        return cuts

    start = len(atlas.vertices)
    index = defaultdict(list)
    for i in ids:
        v = atlas.vertices[i]
        for opts in product(*(pieces(t) for t in sorted(v.pieces))):
            size = prod(z.size[t] for t in opts)
            index[i].append(len(atlas.vertices))
            atlas.vertices.append(v._replace(pieces=frozenset(opts), size=size))
        assert sum(atlas.vertices[k].size for k in index[i]) == v.size
    g = Groups(range(start, len(atlas.vertices)))
    for i, j in pairs:
        for p in index[i]:
            for q in index[j]:
                if g.root(p) != g.root(q) and atlas.pair(p, q)[0] == 1:
                    g.join(p, q)
    reached = {g.root(p) for i in full for p in index[i]}
    count = len(atlas.vertices) - start
    del atlas.vertices[start:]
    return count, g.n, len(reached)


def profile(atlas, intervals, t):
    ids = [i for i, (v, z) in enumerate(candidates()) if v + 1 == t]
    n = len(intervals)
    full = atlas.groups[t, "33"]
    bins = [array("I") for k in range(15)]
    for i, j in combinations(ids, 2):
        p, q = intervals[i]
        u, v = intervals[j]
        lb = ((p & ~v) | (u & ~q)).bit_count()
        if lb < len(bins):
            bins[lb].append(i * n + j)
    count, groups, hit = by_one(
        atlas, ids, full, (divmod(k, n) for a in bins[:2] for k in a)
    )
    lines = [f"pieces {t} {count}", f"groups {t} 1 {groups} {hit}"]
    g = Groups(ids)
    later = defaultdict(list)
    for k, group in enumerate(bins):
        for i, j in later[k]:
            g.join(i, j)
        for code in group:
            i, j = divmod(code, n)
            if g.root(i) == g.root(j):
                continue
            d = atlas.pair(i, j)[0]
            assert d >= k
            if d == k:
                g.join(i, j)
            else:
                later[d].append((i, j))
        if k >= 2:
            lines.append(f"groups {t} {k} {g.n} {len({g.root(i) for i in full})}")
        if g.n == 1:
            break
    if t == 31:
        assert k == 7 and g.n == 1
    else:
        sides = defaultdict(list)
        for i in ids:
            sides[g.root(i)].append(i)
        small, large = sorted(sides.values(), key=len)
        assert [j + 1 for j in small] == list(range(6007, 6015)) and set(full) <= set(
            large
        )
        best = 10**6
        near = []
        for i in small:
            p, q = intervals[i]
            for j in large:
                u, v = intervals[j]
                if ((p & ~v) | (u & ~q)).bit_count() > best:
                    continue
                d, m = atlas.pair(i, j)
                if d < best:
                    best = d
                    near = []
                if d == best:
                    near.append((i, j, m))
        assert best == 20 and len(near) == 4
        lines.append("groups 35 20 1 1")
        for i, j, m in near:
            lines.append(f"last {i + 1} {j + 1} {m}")
    return "".join(line + "\n" for line in lines)


def network(atlas, intervals):
    return "".join(profile(atlas, intervals, t) for t in (31, 35))
