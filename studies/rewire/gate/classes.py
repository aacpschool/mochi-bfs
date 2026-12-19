"""Read the board families from ember. Factor the one-cell move graph."""

import sys
from collections import Counter
from functools import cache
from itertools import product
from math import prod
from pathlib import Path

from families import Families

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "frontiers/ember"))
from decode import Book, encode
from model import N

LEFT = (((7, -1), (9, -1)), ((9, -1), (11, -1)))
RIGHT = (((11, 11), (13, 13)), ((11, 9), (9, 11), (13, 13)))
MOVES = tuple(map(encode, LEFT + RIGHT))
READ = ((7, -1), (9, -1), (9, 1), (11, -1), (9, 11), (11, 11))
SENSOR = tuple(encode([v]) for v in READ)
OBSERVE = sum(SENSOR)


def label(test, mask):
    a, b, c, d, r, s = (int(bool(mask & k)) for k in SENSOR)
    values = {
        "T": b * (1 + d),
        "U": int(not a and (b or c) and d),
        "V": int(not b and not c),
        "R": r,
        "S": s,
    }
    return "".join(str(values[q]) for q in test) or "*"


class Analysis:
    def __init__(self):
        self.z = Families(N)
        self.book = Book()
        self.nodes = self.book.decoder.nodes
        self.convert = cache(self._convert)
        self.factors = cache(self._factors)
        self.views = cache(self._views)

    def _convert(self, r):
        z = self.z
        if r <= N:
            return z.node(r - 1, 0, 1) if r else 1
        row = self.nodes[r - N - 1]
        a, b = self.convert(row[0]), self.convert(row[1])
        if len(row) == 3:
            u = z.union(a, b)
            assert z.size[u] == z.size[a] + z.size[b]
            return u
        assert not z.support(a) & z.support(b)
        return z.product(a, b)

    def _factors(self, r):
        if r <= N:
            return (1 << (r - 1) if r else 0), ()
        row = self.nodes[r - N - 1]
        if len(row) == 3:
            return 0, (self.convert(r),)
        a, x = self.factors(row[0])
        b, y = self.factors(row[1])
        assert not a & b
        return a | b, x + y

    def _views(self, u):
        if u < 2:
            return (0,) if u else ()
        z = self.z
        bit = (1 << z.var[u]) & OBSERVE
        return tuple(
            sorted(set(self.views(z.low[u])) | {x | bit for x in self.views(z.high[u])})
        )

    def decompose(self, root):
        fixed, pieces = self.factors(root)
        used = fixed
        for u in pieces:
            assert not used & self.z.support(u)
            used |= self.z.support(u)
        return fixed, pieces

    def classify(self, root):
        fixed, pieces = self.decompose(root)
        z = self.z
        cells = []
        for factors in product(*(z.components(u) for u in pieces)):
            views = {fixed & OBSERVE}
            for v in factors:
                views = {x | y for x in views for y in self.views(v)}
            cells.append((views, prod(z.size[v] for v in factors)))
        assert sum(n for views, n in cells) == sum(self.book.decoder.at(root).values())
        for x, y in product(("", "T", "U", "V"), ("", "R", "S")):
            test = x + y
            if (3 if x == "T" else 2 if x else 1) * (2 if y else 1) != len(cells):
                continue
            out = Counter()
            for views, n in cells:
                ids = {label(test, v) for v in views}
                if len(ids) != 1:
                    break
                out[ids.pop()] += n
            if len(out) == len(cells):
                return test, dict(sorted(out.items()))
        raise ValueError("unseparated components")
