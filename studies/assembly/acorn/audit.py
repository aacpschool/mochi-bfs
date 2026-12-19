"""Cross-check the compressed proof on explicit boards, including all six skeletons."""

from collections import Counter
from types import SimpleNamespace

from indexing import profile
from tree import Pack, slots


def draw(v):
    """Produce concrete cells and reservations. Omit the origin, keep both entry cells."""
    start = {(1, -1), (2, 0)}
    if not v.arms:
        if v.slots:
            reserve = {
                (x, y)
                for x in range(1, 42)
                for y in range(-29, v.c)
                if (x - y) % 2 == 0 and (x > 2 or y > 2)
            }
            return start, [((2, 0), reserve)]
        return set(v.dist) - {(0, 0)}, []
    a, b = v.arms
    l, r = a.code, b.code
    s, t = a.child.b + 2, b.child.b - v.z
    h, k = s - 2 * (l <= -4), t - 2 * (r <= -4)
    i = s + (-2 if l == -6 else l)
    j = t + (-2 if r == -6 else r)
    body = {(h, -2), (k, 2), (i + 1, -1), (j + 1, 1)}
    for x in range(1, max(i, j), 2):
        body.add((x + 1, 0))
        if x not in (i + 1, j + 1):
            bad = x in (h - 1, h + 1) and x not in (i + 1, i + 3)
            body.add((x, 1 if bad else -1))
    holes = []
    for child, u, sign in ((a.child, s, -1), (b.child, t, 1)):
        pts, blocks = draw(child)
        add = {(u + y, sign * x) for x, y in pts - start}
        assert not (add & body)
        body |= add
        for (p, q), cells in blocks:
            holes.append(((u + q, sign * p), {(u + y, sign * x) for x, y in cells}))
    assert start <= body and len(body) == v.cells
    return body, holes


def around(x, y):
    return ((x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1))


def explicit(v):
    cells, holes = draw(v)
    cells.add((0, 0))
    assert len(cells) == v.cells + 1 and len(holes) == v.slots
    taken = cells.copy()
    for gate, zone in holes:
        assert gate in cells and not (taken & zone)
        taken |= zone
    for x, y in taken - {(0, 0), (1, -1), (2, 0)}:
        assert (x - y) % 2 == 0 and x < v.w and -v.b < y < v.c
        assert x > 2 if y <= 2 else x > -v.z
    d = {(0, 0): 0}
    q = list(d)
    for p in q:
        for r in around(*p):
            if r in cells and r not in d:
                d[r] = d[p] + 1
                q.append(r)
    assert set(d) == cells and max(d.values()) <= v.d
    assert sum(t == v.d for t in d.values()) == v.base
    for gate, zone in holes:
        boundary = {y for x in zone for y in around(*x) if y in taken and y not in zone}
        assert boundary == {gate}
        assert sum(r in zone for r in around(*gate)) == 2
    return d, holes


def audit():
    p = Pack()
    n = total = targets = 0
    for v in p.nodes:
        if v.height > 3 and v.num not in (69, 147):
            continue
        d, holes = explicit(v)
        assert not holes
        n += 1
        total += len(d)
        for pt, time in d.items():
            t, k = v.lookup(pt)
            assert t == time
            if t == v.d:
                assert v.point(k) == pt
                targets += 1
            else:
                assert k is None
        # Rebase one root so that the compressed profile starts at its true time zero.
        vpack = SimpleNamespace(d=v.d, slots=0, nodes=p.nodes)
        counts = Counter(d.values())
        assert {t: n for i, j, n in profile(vpack, [v]) for t in range(i, j)} == counts
    print("nodes", n, "positions", total, "terminals", targets)
    for case, assembly in slots().items():
        c, depth = case
        n = 0
        for v in assembly.roots:
            d, holes = explicit(v)
            for gate, zone in holes:
                assert d[gate] + depth - 2 == v.d
                n += 1
        assert n == assembly.slots
        print("skeletons", 8, "C", c, "D", depth, "reserved", n)


if __name__ == "__main__":
    audit()
