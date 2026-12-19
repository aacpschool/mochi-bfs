"""Compile distance solutions into disjoint sums and Cartesian products.

A leaf j=1..N opens cell j-1. Leaf 0 is the empty selection.
An internal pair [a,b] forms all disjoint unions, [a,b,1] takes either
family. -1 denotes an empty family and is discarded before serialization.
"""

from collections import Counter, defaultdict
from functools import cache

from model import N, bits


def reduce_tests(d, clauses):
    """Propagate unit clauses after one choice. None means a contradiction."""
    while True:
        changed = False
        rest = []
        for row in clauses:
            tests = []
            for v, mask in row:
                allowed = mask & d[v]
                if allowed == d[v]:
                    break
                if allowed:
                    tests.append((v, allowed))
            else:
                if not tests:
                    return None
                if len(tests) == 1:
                    v, mask = tests[0]
                    d[v] = mask
                    changed = True
                else:
                    rest.append(tuple(tests))
        if not changed:
            return tuple(sorted(set(rest)))
        clauses = rest


def parts(d, clauses):
    """Split independent components including cells in no clause."""
    parent = {v: v for v in d}

    def find(v):
        while parent[v] != v:
            v = parent[v]
        return v

    for row in clauses:
        u = find(row[0][0])
        for v, _ in row[1:]:
            parent[find(v)] = u
    groups, tests = defaultdict(list), defaultdict(list)
    for v in d:
        groups[find(v)].append((v, d[v]))
    for row in clauses:
        tests[find(row[0][0])].append(row)
    for root, key in groups.items():
        yield tuple(key), tuple(tests[root])


class Builder:
    def __init__(self):
        self.nodes = []
        self.ids = {}
        self.memo = {}

    def fold(self, seq, plus=False):
        if not plus and -1 in seq:
            return -1
        unit = -1 if plus else 0
        seq = [x for x in seq if x != unit]
        if not seq:
            return unit
        while len(seq) > 1:
            layer = []
            for i in range(0, len(seq) - 1, 2):
                a, b = seq[i], seq[i + 1]
                key = (a, b, 1) if plus else (a, b)
                if key not in self.ids:
                    self.ids[key] = N + 1 + len(self.nodes)
                    self.nodes.append(key)
                layer.append(self.ids[key])
            if len(seq) % 2:
                layer.append(seq[-1])
            seq = layer
        return seq[0]

    def component(self, key, clauses):
        if not clauses:
            ((v, a),) = key
            return self.fold([0 if t == 1 else v + 1 for t in bits(a)], True)
        if (key, clauses) in self.memo:
            return self.memo[key, clauses]
        priority = Counter()
        for row in clauses:
            for v, _ in row:
                priority[v] += 12 // len(row)
        v, a = max(key, key=lambda x: (priority[x[0]], -x[1].bit_count()))
        choices = []
        for t in bits(a):
            d = dict(key)
            d[v] = t
            rest = reduce_tests(d, clauses)
            if rest is not None:
                choices.append(self.combine(d, rest))
        answer = self.fold(choices, True)
        self.memo[key, clauses] = answer
        return answer

    def combine(self, d, clauses):
        return self.fold([self.component(key, c) for key, c in parts(d, clauses)])

    def build(self, d, rows):
        fixed = [v + 1 for v, a in enumerate(d) if a > 1 and a.bit_count() == 1]
        free = {v: a for v, a in enumerate(d) if a.bit_count() > 1}
        root = self.fold([self.fold(fixed), self.combine(free, rows)])
        assert root >= 0
        return root


def polynomial(nodes):
    """Return the generating polynomial in the number of opened cells, sans origin."""

    @cache
    def at(v):
        if v <= N:
            assert v >= 0
            return {int(v > 0): 1}
        row = nodes[v - N - 1]
        a, b = at(row[0]), at(row[1])
        if len(row) == 3:
            return dict(Counter(a) + Counter(b))
        out = Counter()
        for i, s in a.items():
            for j, t in b.items():
                out[i + j] += s * t
        return dict(out)

    return at


class Decoder:
    def __init__(self, nodes):
        self.nodes = nodes
        self.at = polynomial(nodes)

    def select(self, node, size, rank):
        """Zero-based rank within this size. Return an integer bitset."""
        assert 0 <= rank < self.at(node).get(size, 0)
        if node <= N:
            return (1 << (node - 1)) if node else 0
        row = self.nodes[node - N - 1]
        a, b = row[:2]
        if len(row) == 3:
            split = self.at(a).get(size, 0)
            if rank < split:
                return self.select(a, size, rank)
            return self.select(b, size, rank - split)
        for i in sorted(self.at(a)):
            right = self.at(b).get(size - i, 0)
            block = self.at(a)[i] * right
            if rank < block:
                x, y = divmod(rank, right)
                p, q = self.select(a, i, x), self.select(b, size - i, y)
                assert not p & q
                return p | q
            rank -= block
        raise AssertionError("inconsistent ranks")

    def rank(self, root, opened):
        """Inverse of select. Test membership in each branch of a disjoint sum."""

        @cache
        def support(v):
            if v <= N:
                return (1 << (v - 1)) if v else 0
            a, b = self.nodes[v - N - 1][:2]
            return support(a) | support(b)

        @cache
        def visit(v, p):
            if p & ~support(v):
                return None
            if v <= N:
                return 0 if p == support(v) else None
            row = self.nodes[v - N - 1]
            a, b = row[:2]
            n = p.bit_count()
            if len(row) == 3:
                x, y = visit(a, p), visit(b, p)
                assert x is None or y is None
                if x is not None or y is None:
                    return x
                return self.at(a).get(n, 0) + y
            assert not support(a) & support(b)
            left = p & support(a)
            x, y = visit(a, left), visit(b, p ^ left)
            if x is None or y is None:
                return None
            i = left.bit_count()
            offset = sum(
                k * self.at(b).get(n - u, 0) for u, k in self.at(a).items() if u < i
            )
            return offset + x * self.at(b)[n - i] + y

        return visit(root, opened)


def prune(nodes, groups):
    """Remove intermediates in branches subsequently shown impossible."""
    out = []

    @cache
    def translate(x):
        if x <= N:
            assert x >= 0
            return x
        row = nodes[x - N - 1]
        a, b = translate(row[0]), translate(row[1])
        assert a != b
        out.append([a, b, *row[2:]])
        return N + len(out)

    groups = {k: [translate(p) for p in seq] for k, seq in groups.items()}
    return out, groups
