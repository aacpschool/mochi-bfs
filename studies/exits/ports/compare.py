"""Independently check the price tables and the nine physical projections."""

from itertools import combinations

from boards import decode, reach, read
from problem import board, early, near, ports, readers


def coefficients(x):
    a = x[:]
    for b in (1, 2, 4, 8):
        for m in range(16):
            if m & b:
                a[m] -= a[m - b]
    assert all(sum(a[t] for t in range(16) if t & m == t) == x[m] for m in range(16))
    return a


def lists(c, f):
    # Four singleton sets and the pairs AB, BC and CD.
    kinds = (1, 2, 4, 8, 3, 6, 12)
    rows = {
        30: [(44, 37, 52, 52, 43, 16, 26), (45, 39, 54, 53, 42, 14, 25)],
        32: [(44, 38, 55, 59, 43, 15, 26), (45, 39, 56, 59, 42, 14, 26)],
    }[c]
    for m in range(16):
        assert max(sum(v for k, v in zip(kinds, row) if k & m) for row in rows) == f[m]
    assert f[7] - f[6] > f[3] - f[2]


def prices(f):
    # At most four additive scores. A different row may maximize each subset.
    rows = [
        (0, 96, f[6] - 96, f[14] - f[6]),
        (44, 96, 0, f[8]),
        (87, f[7] - 87 - f[4], f[4], 0),
        (87, f[15] - 87 - f[12], f[12] - f[8], f[8]),
    ]
    assert all(min(r) >= 0 for r in rows)
    for m in range(16):
        assert max(sum(r[i] for i in range(4) if m & (1 << i)) for r in rows) == f[m]
    # At least four even with arbitrary real coefficients.
    for x, y in combinations((5, 6, 9, 10), 2):
        assert f[x] + f[y] > f[x & y] + f[x | y]
    return rows


def coverage(c, d, cells):
    dist = reach(c, cells)
    active = {}
    for p, r in sorted(dist.items(), key=lambda pair: pair[1]):
        if r == d - 17:
            active[p] = sum(b for b in (1, 2, 4, 8) if p in ports(c, b))
        elif r > d - 17:
            active[p] = 0
            for q in near(p):
                if dist.get(q) == r - 1:
                    active[p] |= active[q]
    layers = [active[q] for q, t in dist.items() if t == d]
    return [sum(bool(m & k) for k in layers) for m in range(16)]


def nine(c, f):
    both = [m for m in range(16) if m % 4 and m // 4]
    assert len(both) == 9
    # Each mask gets one physical board. Count every target once if
    # some shortest route passes a selected port on that board.
    data = read()
    views = []
    for m in both:
        d, bits = data[c, m]
        cells = decode(c, bits)
        dist = reach(c, cells)
        for q, kind in readers(c, m).items():
            if kind == 2:
                assert dist.get(q) == d
            else:
                assert any(d - 17 <= dist.get(v, -1) <= d - 3 for v in near(q))
        g = coverage(c, d, cells)
        # No goal in these particular examples is served by two ports.
        assert sum(g[k] for k in (1, 2, 4, 8)) == g[15]
        views.append(g)
    assert [max(v) for v in zip(*views)] == f
    # The lower bound uses the universality of the signatures, checked by scan.cpp.
    for m, n in combinations(both, 2):
        a, b = readers(c, m), readers(c, n)
        assert any(a[q] != b[q] for q in a.keys() & b.keys())


def bottleneck():
    def faces(c):
        blocked = set().union(*(near(p) for p in early(c)))
        return {q for q in board(c) - blocked if q[0] % 2 and q[1] <= 3}

    u, v = faces(30), faces(32)
    assert u < v and v - u == {(19, 1), (21, 1)}
    prev = set().union(*(near(q) for q in near((19, 1))))
    assert (prev & v) - {(19, 1)} == {(21, 1), (17, 3)}


def check(scores):
    bottleneck()
    for c in [30, 32]:
        f = [0] + [scores[c, m][0] for m in range(1, 16)]
        n = [0] + [scores[c, m][1] for m in range(1, 16)]
        lists(c, f)
        nine(c, f)
        print("prices", c, *prices(f))
        print("coefficients", c, "goals", *coefficients(f), "corners", *coefficients(n))
