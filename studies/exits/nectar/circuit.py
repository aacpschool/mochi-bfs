"""Disjoint choices and independent products with a height on each leaf."""

from collections import Counter, defaultdict
from functools import cache

from grid import decode, encode
from paths import bits


def simplify(d, rows):
    while True:
        changed = False
        rest = []
        for row in rows:
            known = []
            for v, test in row:
                m = d[v] & test
                if m == d[v]:
                    break
                if m:
                    known.append((v, m))
            else:
                if not known:
                    return None
                if len(known) > 1:
                    rest.append(tuple(known))
                    continue
                v, m = known[0]
                d[v] = m
                changed = True
        rows = tuple(sorted(set(rest)))
        if not changed:
            return rows


def parts(labels, clauses):
    parent = {v: v for v in labels}

    def root(v):
        while v != parent[v]:
            v = parent[v]
        return v

    for clause in clauses:
        v = root(clause[0][0])
        for w, _ in clause[1:]:
            parent[root(w)] = v
    assignments = defaultdict(list)
    conditions = defaultdict(list)
    for v, m in labels.items():
        assignments[root(v)].append((v, m))
    for row in clauses:
        conditions[root(row[0][0])].append(row)
    for r, group in assignments.items():
        yield tuple(group), tuple(conditions[r])


def leaf(cell, bit, d):
    if bit == 1:
        return 0
    extra = max(0, bit.bit_length() - 1 - d)
    assert extra < 8
    return 8 * encode(cell) + extra


class Builder:
    # Negative references count from -1 in construction order.
    # Zero is a closed cell. A positive leaf records a cell and how late it opens.
    # None is a contradiction.
    def __init__(self):
        self.ids = {}

    def merge(self, items, choice=False):
        if not choice and None in items:
            return None
        seq = [q for q in items if (q is not None if choice else q != 0)]
        if not seq:
            return None if choice else 0
        while len(seq) > 1:
            layer = []
            for i in range(1, len(seq), 2):
                a, b = seq[i - 1 : i + 1]
                row = (a, b, 1) if choice else (a, b)
                layer.append(self.ids.setdefault(row, -1 - len(self.ids)))
            if len(seq) % 2:
                layer.append(seq[-1])
            seq = layer
        return seq[0]

    def compile(self, g, d, masks, rules):
        @cache
        def component(labels, tests):
            if not tests:
                ((i, m),) = labels
                return self.merge([leaf(g.cells[i], b, d) for b in bits(m)], True)
            score = Counter()
            for row in tests:
                for v, _ in row:
                    score[v] += 60 // len(row)
            i, m = max(labels, key=lambda p: (score[p[0]], -p[1].bit_count()))
            children = []
            for bit in bits(m):
                sub = dict(labels)
                sub[i] = bit
                rest = simplify(sub, tests)
                if rest is not None:
                    children.append(combine(sub, rest))
            return self.merge(children, True)

        def combine(labels, rows):
            return self.merge([component(key, r) for key, r in parts(labels, rows)])

        fixed = []
        free = {}
        for i, m in enumerate(masks):
            if m.bit_count() == 1:
                if m != 1:
                    fixed.append(leaf(g.cells[i], m, d))
            else:
                free[i] = m
        q = self.merge([self.merge(fixed), combine(free, rules)])
        component.cache_clear()
        assert q is not None
        return q

    def pack(self, roots):
        rows = list(self.ids)
        used = []

        @cache
        def remap(k):
            if k >= 0:
                return k
            a, b, *kind = rows[-k - 1]
            u, v = remap(a), remap(b)
            # A repeated alternative would give two distance assignments to
            # the same board. All rows retained here have completions.
            assert u != v
            used.append([u, v, *kind])
            return -len(used)

        a = {key: remap(v) for key, v in roots.items()}
        return used, a


class CounterTable:
    def __init__(self, nodes):
        self.nodes = nodes

        @cache
        def count(u, h):
            if h < 0:
                return 0
            if u >= 0:
                return int(u % 8 <= h)
            a, b, *add = nodes[-u - 1]
            x, y = count(a, h), count(b, h)
            return x + y if add else x * y

        self.count = count

    def exact(self, u, h):
        return self.count(u, h) - self.count(u, h - 1)

    def heights(self, root):
        values = [self.exact(root, i) for i in range(8)]
        assert sum(values)
        while not values[-1]:
            values.pop()
        return values

    def polynomial(self, root, h):
        # Evaluate at a power of two larger than the sum of all coefficients.
        # A repeated power denotes a different number of occupied cells.
        shift = self.count(root, 7).bit_length()
        base = 1 << shift

        @cache
        def value(k):
            if k == 0:
                return 1
            if k > 0:
                return base if k % 8 <= h else 0
            a, b, *add = self.nodes[-k - 1]
            return value(a) + value(b) if add else value(a) * value(b)

        raw = value(root)
        value.cache_clear()
        out = {}
        i = 1  # include the origin
        while raw:
            n = raw & (base - 1)
            if n:
                out[i] = n
            raw >>= shift
            i += 1
        assert sum(out.values()) == self.count(root, h)
        return out

    def split(self, u, h):
        # Disjoint possibilities for the maximum of the two child heights.
        a, b, *choice = self.nodes[-u - 1]
        if choice:
            for k in [a, b]:
                yield self.exact(k, h), ((k, h),)
        else:
            for x in range(h + 1):
                for y in [h] if x < h else range(h + 1):
                    yield self.exact(a, x) * self.exact(b, y), ((a, x), (b, y))

    def select(self, root, h, rank):
        assert 0 <= rank < self.exact(root, h)
        cells = set()

        def visit(u, t, r):
            if u >= 0:
                assert r == 0 and u % 8 == t
                if u:
                    p = decode(u // 8)
                    assert p not in cells
                    cells.add(p)
                return
            for n, items in self.split(u, t):
                if r < n:
                    for child, level in reversed(items):
                        r, left = divmod(r, self.exact(child, level))
                        visit(child, level, left)
                    assert r == 0
                    return
                r -= n
            raise AssertionError("rank outside family")

        visit(root, h, rank)
        return cells

    def locate(self, root, cells):
        @cache
        def support(k):
            if k >= 0:
                return 1 << (k // 8) if k else 0
            a, b = self.nodes[-k - 1][:2]
            return support(a) | support(b)

        @cache
        def visit(k, mask):
            if mask & ~support(k):
                return None
            if k >= 0:
                return (k % 8, 0) if support(k) == mask else None
            a, b, *choice = self.nodes[-k - 1]
            if choice:
                x, y = visit(a, mask), visit(b, mask)
                assert x is None or y is None
                if x is not None or y is None:
                    return x
                return y[0], self.exact(a, y[0]) + y[1]
            assert support(a) & support(b) == 0
            p, q = visit(a, mask & support(a)), visit(b, mask & support(b))
            if p is None or q is None:
                return None
            h = max(p[0], q[0])
            offset = 0
            for n, items in self.split(k, h):
                if items == ((a, p[0]), (b, q[0])):
                    return h, offset + p[1] * self.exact(b, q[0]) + q[1]
                offset += n
            raise AssertionError("missing height")

        ans = visit(root, sum(1 << encode(q) for q in cells))
        support.cache_clear()
        visit.cache_clear()
        return ans
