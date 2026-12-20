"""Every closest edit, plus sharp lower bounds on how many cells to read."""

from collections import Counter, defaultdict
from functools import reduce
from itertools import product
from operator import or_

from distance import HERE, Atlas, add, decode, frame
from model import CELLS

CHOICES = (((12, 12), (13, 13)), ((20, 14), (20, 16)), ((22, 18), (24, 18)))


def part(v):
    side = v.turn == 31 if v.m < 68 else 13 <= v.k <= 24
    return str(v.m) + ("a" if side else "b")


def edits(atlas, contacts):
    out = defaultdict(dict)
    for line in contacts:
        m, k, c, l, d, t, n = line.split()
        m = int(m)
        i = atlas.lookup[m, int(k), c]
        j = atlas.lookup[m, int(l), d]
        if part(atlas.vertices[i]).endswith("b"):
            i, j = j, i
        assert part(atlas.vertices[j]).endswith("b")
        table = atlas.pair(i, j, patterns=True)
        assert sum(w for w, x, y in table.values()) == int(n)
        for w, x, y in table.values():
            assert (x ^ y).bit_count() == int(t)
            add(out[m], w, x, y)
    assert list(map(len, map(out.get, (64, 67, 68, 69)))) == [8, 8, 1, 1]
    assert out[68].keys() == out[69].keys()
    return out


def pack(mask):
    return frame.pack(decode.unpack(mask))


def parse(code):
    return decode.encode(frame.unpack(code))


def weights():
    return {
        label: parse(code)
        for label, code in (
            row.split() for row in (HERE / "weights.txt").read_text().splitlines()
        )
    }


def extrema(atlas, coeff):
    """Min and max score for every layer, over the exact families of ember."""
    assert len(coeff) == len(CELLS)
    lo = [0, *coeff]
    hi = lo.copy()
    for node in atlas.analysis.book.decoder.nodes:
        a, b = node[:2]
        if len(node) == 3:
            lo.append(min(lo[a], lo[b]))
            hi.append(max(hi[a], hi[b]))
        else:
            lo.append(lo[a] + lo[b])
            hi.append(hi[a] + hi[b])
    bounds = defaultdict(list)
    for v in atlas.vertices:
        r = atlas.analysis.book.groups[v.m][v.k - 1]
        bounds[part(v)].append((lo[r], hi[r]))
    return {
        key: (min(x for x, y in pairs), max(y for x, y in pairs))
        for key, pairs in bounds.items()
    }


def signed(atlas, terms, scale):
    w = [sum(n for n, bits in terms if bits >> i & 1) for i in range(len(CELLS))]
    assert max(map(abs, w)) == scale
    b = extrema(atlas, w)
    l, h = b["67a"][0], b["67b"][1]
    assert l - h == scale * 67
    return l, h, sum(abs(a) for a in w), sum(bool(a) for a in w)


def costs(atlas, table):
    pos = reduce(or_, (x for x, y in table))
    neg = reduce(or_, (y for x, y in table))
    mandatory = pos | neg
    assert not pos & neg and mandatory.bit_count() == 70
    variable = decode.encode(v for pair in CHOICES for v in pair)
    assert variable & neg == variable
    assert set(table) == {
        (pos, neg ^ variable ^ decode.encode(triple)) for triple in product(*CHOICES)
    }
    marks = weights()
    visible = marks["visible"]
    assert not mandatory & ~visible and visible.bit_count() == 79
    projected = Atlas(visible)
    a, b = (
        [i for i, v in enumerate(projected.vertices) if part(v) == group]
        for group in ("67a", "67b")
    )
    assert (len(a), len(b)) == (48, 216)
    assert min(projected.pair(i, j)[0] for i in a for j in b) == 67
    plus, minus = marks["plus"], marks["minus"]
    assert not plus & minus and plus.bit_count() == minus.bit_count() == 41
    assert signed(atlas, [(1, plus), (-1, minus)], 1) == (38, -29, 82, 82)
    half = [(2, marks["pos2"]), (-2, marks["neg2"]), (-1, marks["neg1"])]
    assert signed(atlas, half, 2) == (72, -62, 163, 83)

    def forced_score(p):
        return (pos & p).bit_count() - (neg & p).bit_count()

    rows = []
    terms = []
    delta = Counter()
    for line in (HERE / "samples.txt").read_text().splitlines():
        n, u, v = line.split()
        n = int(n)
        p, q = parse(u), parse(v)
        assert [part(atlas.vertices[atlas.identify(z)]) for z in (p, q)] == [
            "67a",
            "67b",
        ]
        if not n:
            rows.append((67 - ((p ^ q) & mandatory).bit_count(), (p ^ q) & ~mandatory))
        else:
            assert n > 0
            terms.append((n, 67 - forced_score(p) + forced_score(q)))
            for i in range(len(CELLS)):
                if (p ^ q) & ~mandatory & (1 << i):
                    delta[i] += n if p >> i & 1 else -n

    # Eight extras would have to lie in U. All three cells in C & U
    # would be necessary, yet seven of eight extras have to be in D & U.
    assert [d for d, cells in rows] == [1, 7, 3, 7]
    a, b, c, d = (x for _, x in rows)
    assert not a & b
    u = a | b
    assert [s.bit_count() for _, s in rows] == [2, 22, 9, 29]
    assert (c & u).bit_count() == 3 and (d & u).bit_count() == 20
    assert d & u == d & b and (c & u & ~d).bit_count() == 1
    assert not a & c
    assert terms == [(2, 2), (2, 2), (1, 1), (1, 4), (1, 7), (1, 7)]
    assert sum(n * d for n, d in terms) == 27
    assert {CELLS[i]: x for i, x in delta.items() if abs(x) > 2} == {
        (5, 11): -4,
        (24, 14): 3,
        (21, 15): 3,
    }
    return mandatory
