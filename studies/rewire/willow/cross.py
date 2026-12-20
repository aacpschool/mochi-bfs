"""Compare all pairs of last layers on opposite sides. Keep all minimum edits."""

from collections import defaultdict
from functools import cache, reduce
from itertools import product
from math import prod
from operator import and_

from families67 import counts
from network import network
from pool import HERE, candidates, category, gap, pack

# isort: split
import distance
from classes import Analysis
from decode import unpack
from families import Families
from model import N, bfs


class Layers(Analysis):
    def __init__(self, nodes):
        self.nodes = nodes
        self.z = Families(N)
        self.convert = cache(self._convert)
        self.factors = cache(self._factors)


class Atlas(distance.Atlas):
    """Same engine as leap, with one vertex for the entire last layer."""

    def __init__(self, nodes, roots):
        self.visible = None
        self.analysis = Layers(nodes)
        z = self.z = self.analysis.z
        self.combo = cache(lambda p: reduce(z.product, p, 1))
        self.block = cache(self._block)
        self.variants = cache(lambda a, b, d: self._block(a, b, d, True))
        self.example = cache(z.example)
        self.vertices = []
        self.lookup = {}
        self.groups = defaultdict(list)
        for j, (r, (t, last)) in enumerate(zip(roots, candidates(), strict=True)):
            fixed, pieces = self.analysis.decompose(r)
            amount = prod(z.size[u] for u in pieces)
            assert amount > 0 and last not in self.lookup
            self.vertices.append(
                distance.Component(67, j, "", fixed, frozenset(pieces), amount, t + 1)
            )
            self.lookup[last] = j
            self.groups[category()[last]].append(j)
            example = fixed | sum(self.example(u) for u in pieces)
            levels = bfs(unpack(example))
            assert levels[37] == last and (16, 2) in levels[t]

    def identify(self, mask):
        return self.lookup[frozenset(bfs(unpack(mask))[37])]


def nearest(x, turn, nodes, roots):
    """A full board minimizing distance to x. The root cost omits |x|."""
    score = [0] + [1 - 2 * (x >> j & 1) for j in range(N)]
    bits = [0] + [1 << j for j in range(N)]
    for a, b, *plus in nodes:
        if plus:
            u = a if score[a] <= score[b] else b
            score.append(score[u])
            bits.append(bits[u])
        else:
            score.append(score[a] + score[b])
            bits.append(bits[a] | bits[b])
    dist, _j, r = min(
        (score[r] + x.bit_count(), j, r)
        for j, (r, (t, last)) in enumerate(zip(roots, candidates(), strict=True))
        if len(last) == 100 and t + 1 == turn
    )
    assert (x ^ bits[r]).bit_count() == dist
    return bits[r]


def changes(b, table):
    """Order the eight directed edit patterns by three binary choices."""
    off = reduce(and_, (x for x, y in table))
    on = reduce(and_, (y for x, y in table))
    options = [[(12, 12), (13, 13)]]
    if b == "32":
        options.append([(17, 9), (18, 8)])
        last = [[(21, 13)], [(22, 14)]]
    else:
        options.append([(20, 14), (20, 16)])
        last = (
            [[(22, 18)], [(24, 18)]]
            if b == "33"
            else [[(23, 19), (24, 18)], [(26, 18), (27, 19)]]
        )
    choice = [
        (off, on | distance.decode.encode([x, y, *z]))
        for x, y, z in product(*options, last)
    ]
    assert len(set(choice)) == 8 and set(choice) == table.keys()
    return choice


def restoration(atlas, intervals, i, must, may, bound):
    """A superset of the boards at one end of this directed edit.

    Keep cells forced by the other board. Intersect the resulting mask
    with each independent factor, then compare to the full families.
    """
    if not bound:
        return
    v = atlas.vertices[i]
    near = []
    for j in atlas.groups[v.turn, "33"]:
        u, w = intervals[j]
        if ((must & ~w) | (u & ~may)).bit_count() < bound:
            near.append(j)
    if not near:
        return
    z = atlas.z
    assert not (must & ~intervals[i][1] or v.fixed & ~may)

    @cache
    def choose(u, need):
        if u < 2:
            return u if not need else 0
        k = z.var[u]
        bit = 1 << k
        lo = 0 if need & bit else choose(z.low[u], need)
        hi = choose(z.high[u], need & ~bit) if may & bit else 0
        return z.node(k, lo, hi)

    pieces = frozenset(choose(u, must & z.support(u)) for u in v.pieces) - {1}
    size = prod(z.size[u] for u in pieces)
    assert 0 < size <= v.size
    atlas.vertices.append(v._replace(pieces=pieces, size=size))
    try:
        assert all(atlas.pair(-1, j)[0] >= bound for j in near)
    finally:
        atlas.vertices.pop()


def compare(atlas, intervals, a, b):
    best = N + 1
    keep = []
    for i in atlas.groups[31, a]:
        p, q = intervals[i]
        for j in atlas.groups[35, b]:
            u, v = intervals[j]
            if (p & ~v).bit_count() + (u & ~q).bit_count() > best:
                continue
            d, n = atlas.pair(i, j)
            if d < best:
                best = d
                keep = []
            if d == best:
                keep.append((i, j, n))
    ways = sum(n for i, j, n in keep)
    assert best == gap(a, b) and len(keep) == (8 if b == "D" else 4)
    table = {}
    for i, j, n in keep:
        variants = atlas.pair(i, j, patterns=True)
        assert n == sum(v[0] for v in variants.values())
        p, q = intervals[i]
        u, v = intervals[j]
        for (off, on), (total, x, y) in variants.items():
            restoration(
                atlas,
                intervals,
                i,
                p | off | (u & ~on),
                q & (v | off) & ~on,
                2 * (a == "32"),
            )
            restoration(
                atlas,
                intervals,
                j,
                u | on | (p & ~off),
                v & (q | on) & ~off,
                {"33": 0, "D": 2, "32": 12}[b],
            )
            distance.add(table, total, x, y)
    assert sum(v[0] for v in table.values()) == ways
    return best, keep, table


def summary(nodes, roots, examples=False):
    amounts, intervals = counts(nodes, roots)
    atlas = Atlas(nodes, roots)
    log = []
    routes = []
    for (t, k), ids in sorted(atlas.groups.items()):
        n = sum(atlas.vertices[i].size for i in ids)
        amounts[t, 33 if k == "33" else 32] -= n
        log.append(f"group {t} {k} {len(ids)} {n}")
    assert not any(amounts.values())
    for a, b in product(("33", "32"), ("33", "D", "32")):
        d, keep, table = compare(atlas, intervals, a, b)
        log.append(f"gap {a} {b} {d} {sum(n for i, j, n in keep)}")
        for i, j, n in keep:
            log.append(f"layers {i + 1} {j + 1} {n}")
        for h, key in enumerate(changes(b, table), 1):
            n, x, y = table[key]
            u, v = key
            log.append(f"edit {h} {n} {pack(unpack(u))} {pack(unpack(v))}")
            if examples:
                p = x if a == "33" else nearest(x, 31, nodes, roots)
                q = y if b == "33" else nearest(y, 35, nodes, roots)
                assert (p ^ x).bit_count() == 2 * (a == "32") and (
                    q ^ y
                ).bit_count() == {"33": 0, "D": 2, "32": 12}[b]
                codes = " ".join(pack(unpack(z)) for z in (p, x, y, q))
                routes.append(f"{a} {b} {h} {codes}")
        print("gap", a, b, d, "pairs", len(keep), "edits", len(table), flush=True)
    assert network(atlas, intervals) == (HERE / "network.txt").read_text()
    return "".join(x + "\n" for x in log), "".join(x + "\n" for x in routes)
