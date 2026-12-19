"""Families of finite sets, as zero-suppressed binary decision diagrams.

0 is the empty family, 1 contains just the empty set.
Each nonterminal has a first variable and two families of suffixes.
"""

from functools import cache


class Families:
    def __init__(self, n):
        self.n = n
        self.var = [n, n]
        self.low = [-1, -1]
        self.high = [-1, -1]
        self.size = [0, 1]
        self.lookup = {}
        for name in ("union", "product", "overlap", "components", "support"):
            setattr(self, name, cache(getattr(self, name)))

    def node(self, v, lo, hi):
        if hi == 0:
            return lo
        key = v, lo, hi
        if key not in self.lookup:
            assert v < min(self.var[lo], self.var[hi])
            self.lookup[key] = len(self.var)
            self.var.append(v)
            self.low.append(lo)
            self.high.append(hi)
            self.size.append(self.size[lo] + self.size[hi])
        return self.lookup[key]

    def split(self, u, v):
        assert v <= self.var[u]
        return (self.low[u], self.high[u]) if self.var[u] == v else (u, 0)

    def union(self, a, b):
        if not a or a == b:
            return b
        if not b:
            return a
        v = min(self.var[a], self.var[b])
        s, t = self.split(a, v)
        x, y = self.split(b, v)
        return self.node(v, self.union(s, x), self.union(t, y))

    def product(self, a, b):
        if not a or not b:
            return 0
        if a == 1:
            return b
        if b == 1:
            return a
        if self.var[a] > self.var[b]:
            a, b = b, a
        assert self.var[a] < self.var[b]
        return self.node(
            self.var[a], self.product(self.low[a], b), self.product(self.high[a], b)
        )

    def overlap(self, a, b):
        if not a or not b:
            return False
        if a == b:
            return True
        v = min(self.var[a], self.var[b])
        s, t = self.split(a, v)
        x, y = self.split(b, v)
        return self.overlap(s, x) or self.overlap(t, y)

    def support(self, u):
        if u < 2:
            return 0
        return (
            (1 << self.var[u]) | self.support(self.low[u]) | self.support(self.high[u])
        )

    def member(self, u, mask):
        while u > 1:
            bit = 1 << self.var[u]
            if mask & bit:
                u = self.high[u]
                mask ^= bit
            else:
                u = self.low[u]
        return u == 1 and mask == 0

    def example(self, u):
        assert u
        p = 0
        while u > 1:
            if self.low[u]:
                u = self.low[u]
            else:
                p |= 1 << self.var[u]
                u = self.high[u]
        return p

    def components(self, u):
        if u == 0:
            return ()
        if u == 1:
            return (1,)
        a, b = self.components(self.low[u]), self.components(self.high[u])
        parent = list(range(len(a) + len(b)))

        def find(i):
            while parent[i] != i:
                i = parent[i]
            return i

        for i, x in enumerate(a):
            for j, y in enumerate(b, len(a)):
                if self.overlap(x, y):
                    parent[find(j)] = find(i)
        labels = {}
        for branch, seq in enumerate((a, b)):
            for i, t in enumerate(seq, len(a) * branch):
                row = labels.setdefault(find(i), [0, 0])
                row[branch] = self.union(row[branch], t)
        out = tuple(self.node(self.var[u], x, y) for x, y in labels.values())
        assert sum(self.size[c] for c in out) == self.size[u]
        return out

    def differences(self, x, y):
        """All masks attaining minimum Hamming distance between two families."""

        @cache
        def visit(a, b):
            if not a or not b:
                return self.n + 1, ()
            if a == b:
                return 0, (0,)
            v = min(self.var[a], self.var[b])
            r = self.split(a, v)
            s = self.split(b, v)
            best = self.n + 1
            masks = set()
            for i in (0, 1):
                for j in (0, 1):
                    cost, edits = visit(r[i], s[j])
                    cost += int(i != j)
                    if cost < best:
                        masks.clear()
                        best = cost
                    if cost == best:
                        mask = (1 << v) if i != j else 0
                        masks.update(m | mask for m in edits)
            return best, tuple(sorted(masks))

        result = visit(x, y)
        visit.cache_clear()
        return result

    def bridge(self, x, y, mask=0):
        """Return a member of x whose XOR with mask is a member of y, if any."""

        @cache
        def step(a, b, remaining):
            if not a or not b:
                return None
            if not remaining:
                if not self.overlap(a, b):
                    return None
                if a == b:
                    return self.example(a)
            v = min(self.var[a], self.var[b])
            if v == self.n or (remaining and remaining & ((1 << v) - 1)):
                return None
            r, s = self.split(a, v), self.split(b, v)
            change = (remaining >> v) & 1
            for i in (0, 1):
                q = step(r[i], s[i ^ change], remaining ^ (change << v))
                if q is not None:
                    return q | (i << v)
            return None

        result = step(x, y, mask)
        step.cache_clear()
        return result
