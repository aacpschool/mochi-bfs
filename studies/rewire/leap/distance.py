"""Exact Hamming distance, multiplicity and one minimizing pair between components."""

import sys
from functools import cache, reduce
from itertools import product
from math import prod
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in ("gate", "../frontiers/ember")]
import decode
from classes import Analysis, label
from model import bfs, frame, last_layers


class Component(NamedTuple):
    m: int
    k: int
    tag: str
    fixed: int
    pieces: frozenset
    size: int
    turn: int

    def key(self):
        return self.m, self.k, self.tag


def add(table, n, x, y):
    """Collect counts by the directed changes. Keep one representative."""
    key = x & ~y, y & ~x
    if key in table:
        m, x, y = table[key]
        n += m
    table[key] = n, x, y


class Atlas:
    def __init__(self, visible=None):
        self.visible = visible
        self.analysis = Analysis()
        self.z = self.analysis.z
        self.goals = last_layers()
        self.vertices = []
        self.lookup = {}
        self.combo = cache(lambda p: reduce(self.z.product, p, 1))
        self.block = cache(self._block)
        self.tests = {}
        self.example = cache(self.z.example)
        self.variants = cache(lambda a, b, d: self._block(a, b, d, True))
        for m, seq in sorted(self.analysis.book.groups.items()):
            for k, root in enumerate(seq, 1):
                self.build(m, k, root)
        assert len(self.lookup) == len(self.vertices) == 824

        if visible is not None:
            self._project(visible)

    def _project(self, visible):
        """Replace each vertex by its distinct restrictions to the marked cells."""
        z = self.z

        @cache
        def restrict(u):
            if u < 2:
                return u
            a, b = restrict(z.low[u]), restrict(z.high[u])
            v = z.var[u]
            return z.node(v, a, b) if visible >> v & 1 else z.union(a, b)

        for i, v in enumerate(self.vertices):
            pieces = frozenset(restrict(t) for t in v.pieces) - {1}
            size = prod(z.size[t] for t in pieces)
            assert 0 < size <= v.size
            self.vertices[i] = v._replace(
                fixed=v.fixed & visible, pieces=pieces, size=size
            )

    def build(self, m, k, root):
        test, groups = self.analysis.classify(root)
        self.tests[m, k] = test
        fixed, pieces = self.analysis.decompose(root)
        options = {}
        z = self.z
        for choice in product(*(z.components(u) for u in pieces)):
            p = fixed | sum(map(self.example, choice))
            tag = label(test, p)
            size = prod(z.size[t] for t in choice)
            assert tag not in options and groups[tag] == size
            layers = bfs(decode.unpack(p))
            assert layers[37] == self.goals[m][k - 1]
            turn = next(i + 1 for i, row in enumerate(layers) if (16, 2) in row)
            assert turn in (31, 35)
            options[tag] = Component(m, k, tag, fixed, frozenset(choice), size, turn)
        for tag, c in sorted(options.items()):
            self.lookup[c.key()] = len(self.vertices)
            self.vertices.append(c)

    def identify(self, p):
        last = bfs(decode.unpack(p))[37]
        m = len(last - frame.old_sites())
        if m not in self.goals:
            raise ValueError("Unsupported score")
        k = self.goals[m].index(last) + 1
        tag = label(self.tests[m, k], p)
        return self.lookup[m, k, tag]

    def _block(self, left, right, delta, trace=False):
        # The cells in delta already cost one in the fixed parts.
        # At these cells a mismatch between the variable parts saves one.
        z = self.z

        @cache
        def best(a, b):
            if not a or not b:
                return 2 * z.n + 1, 0, 0, 0
            if a == b:
                sample = self.example(a)
                return 0, z.size[a], sample, sample
            v = min(z.var[a], z.var[b])
            s, t = z.split(a, v), z.split(b, v)
            bit = 1 << v
            penalty = -1 if delta & bit else 1
            cost, ways, x, y = 2 * z.n + 1, 0, 0, 0
            for i in (0, 1):
                for j in (0, 1):
                    if not (s[i] and t[j]):
                        continue
                    d, n, p, q = best(s[i], t[j])
                    if i != j:
                        d += penalty
                    if d < cost:
                        cost, ways = d, n
                        x, y = p | (i << v), q | (j << v)
                    elif d == cost:
                        ways += n
            return cost, ways, x, y

        @cache
        def tracebacks(a, b):
            if a == b:
                u = self.example(a)
                return {(0, 0): (z.size[a], u, u)}
            out = {}
            k = min(z.var[a], z.var[b])
            w = -1 if delta >> k & 1 else 1
            for i, s in enumerate(z.split(a, k)):
                for j, t in enumerate(z.split(b, k)):
                    if s and t and best(s, t)[0] + (i ^ j) * w == best(a, b)[0]:
                        for n, x, y in tracebacks(s, t).values():
                            add(out, n, x | (i << k), y | (j << k))
            assert sum(n for n, _, _ in out.values()) == best(a, b)[1]
            return out

        a, b = self.combo(left), self.combo(right)
        assert not delta & z.support(a) & z.support(b)
        answer = best(a, b)
        if trace:
            result = tracebacks(a, b)
            tracebacks.cache_clear()
            best.cache_clear()
            return result
        best.cache_clear()
        d, _n, p, q = answer
        assert d + delta.bit_count() == (p ^ q ^ delta).bit_count()
        assert z.member(a, p) and z.member(b, q)
        return answer

    def pair(self, i, j, witness=False, patterns=False):
        assert self.visible is None or not (witness or patterns)
        a, b = self.vertices[i], self.vertices[j]
        z = self.z
        delta = a.fixed ^ b.fixed
        score = delta.bit_count()
        left, right = a.pieces, b.pieces
        common = left & right
        ways = prod(z.size[t] for t in common)
        if witness or patterns:
            choices = sum(map(self.example, common))
            x, y = a.fixed | choices, b.fixed | choices
        if patterns:
            table = {}
            add(table, ways, x, y)
        # Intersecting supports can interact. Components in the overlap
        # graph have disjoint supports, so their costs add and counts multiply.
        todo = {t: z.support(t) for t in left ^ right}
        while todo:
            u, area = todo.popitem()
            group = {u}
            while True:
                more = {v for v, s in todo.items() if s & area}
                if not more:
                    break
                for v in more:
                    area |= todo.pop(v)
                group.update(more)
            g, h = tuple(sorted(group & left)), tuple(sorted(group & right))
            if g <= h:
                d, n, p, q = self.block(g, h, area & delta)
            else:
                d, n, q, p = self.block(h, g, area & delta)
            ways *= n
            score += d
            if patterns:
                out = {}
                for n1, x1, y1 in table.values():
                    for n2, x2, y2 in self.variants(g, h, delta & area).values():
                        add(out, n1 * n2, x1 | x2, y1 | y2)
                table = out
            if witness:
                x |= p
                y |= q
        assert 0 < ways <= a.size * b.size
        if patterns:
            assert ways == sum(n for n, _, _ in table.values())
            for n, x, y in table.values():
                assert (x ^ y).bit_count() == score
                assert self.identify(x) == i and self.identify(y) == j
            return table
        if witness:
            assert (x ^ y).bit_count() == score
            assert self.identify(x) == i and self.identify(y) == j
            return score, ways, x, y
        return score, ways
