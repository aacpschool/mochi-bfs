"""Verify the real lower bound, then the six conditional substitutions."""

from fractions import Fraction

from indexing import copies, profile, trace
from tree import Pack, near, slots
from try_tile import example, score


def check_record():
    p = Pack()
    v = p.nodes
    weights = copies(v, p.roots)
    assert all(weights[t] for t in v)
    leaves = [t for t in v if not t.arms]
    joins = [t for t in v if t.arms]
    m = sum(weights[t] for t in leaves)
    assert m == 8 * 2**p.height and sum(weights[t] * t.base for t in leaves) == p.base
    print("height", p.height, "tiles", len(leaves), "copies", m)
    print("joins", len(joins), "largest tail", max(len(t.dist) for t in joins))
    for t in sorted(leaves, key=lambda t: -weights[t])[:3]:
        print("tile", t.num, "D", t.d, "F", t.base, "copies", weights[t])
    release = [t for t in joins if (t.arms[0].u - t.arms[1].u) * t.arms[0].child.z > 0]
    print("aligned offsets", len(release), "copies", sum(weights[t] for t in release))
    # The average leaf widths also recover the normalization independently.
    x = sum(weights[t] * (t.w + 1) for t in leaves)
    y = sum(weights[t] * (t.b + t.c + 2) for t in leaves)
    assert 8 * (1 << p.height) * x * y == 2 * m * m * p.area
    for i in (69, 110):
        t = v[i]
        print(
            "join",
            i,
            "WBC",
            t.w,
            t.b,
            t.c,
            "D",
            t.d,
            "F",
            t.base,
            "arms",
            *((a.u, a.child.z, a.code, a.delay) for a in t.arms),
        )
    for roots in [[r] for r in p.roots] + [p.roots]:
        z = profile(p, roots)
        assert z[-1] == (p.d, p.d + 1, sum(r.base for r in roots))
        assert max(n for i, j, n in z[:-1]) < z[-1][2]
        if len(roots) > 1:
            print(
                "intervals",
                len(z),
                "steps",
                p.d + 1,
                "cells including origins",
                sum(r.cells + 1 for r in roots),
            )
            for i, j, n in z[-4:]:
                print("layer", i, j, n)
    start = 0
    for root in p.roots:
        for k in (start, start + root.base // 2, start + root.base - 1):
            for t in (0, 1, p.d // 2, p.d - 64, p.d - 1):
                i, q = trace(p, k, t)
                j, r = trace(p, k, t + 1)
                assert i == j and q in near(r)
        start += root.base
    print("sample", trace(p, 12345678901234, 12345678), trace(p, 12345678901234, p.d))
    print("acorn replay")
    print("W", p.w, "B", p.b, "nodes", len(v))
    for i, t in enumerate(p.roots):
        print(i, "w", t.w, "b", t.b, "c", t.c, "cells", t.cells, "D", t.d, "F", t.base)
    print("total", p.base, "area", p.area)
    print("lower", p.ratio())
    assert Fraction(10433367, 51199072) < p.ratio() < Fraction(51, 250)


def check_slots():
    templates = slots()
    print("conditional C D W B time fixed slots need area numerator surplus")
    for (c, d), p in templates.items():
        goal = 273 if c == 30 else 282
        assert p.ratio(goal - 1) < Fraction(51, 250) < p.ratio(goal)
        total = p.base + p.slots * goal
        print(
            c,
            d,
            p.w,
            p.b,
            p.d,
            p.base,
            p.slots,
            goal,
            p.area,
            total,
            250 * total - 51 * p.area,
        )
    for c, d, f in [(30, 55, 272), (32, 53, 281), (32, 55, 281)]:
        actual = list(score(c, example(c, d), templates))
        assert (d, f, templates[c, d].ratio(f)) in actual


if __name__ == "__main__":
    check_record()
    check_slots()
