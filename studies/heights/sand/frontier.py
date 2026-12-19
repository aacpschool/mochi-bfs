"""Exact rational breakpoints for the width and open-cell constraints."""

from fractions import Fraction as F
from itertools import pairwise

# Each strip has its through length t along the outside and common length s.
# E has two interior strands, O has one (after joining any extra strands).
# Values below are (s,t) per column.
A = [
    None,
    *map(
        F,
        [
            "1",
            "3/2",
            "2",
            "8/3",
            "22/7",
            "15/4",
            "13/3",
            "39/8",
            "11/2",
            "55/9",
            "27/4",
        ],
    ),
]
EVEN = {6: "40/11", 7: "21/5", 8: "34/7", 10: "6", 11: "47/7"}


def alpha(h):
    return A[h] if h < len(A) else F(2 * (h - 1), 3)


def even(h):
    return F(EVEN[h]) if h in EVEN else alpha(h)


def bands(h):
    a = alpha(h - 2)
    if h <= 4:
        return {"B": (a, F(1))}
    d = {"E0": (even(h - 2), F(1))}
    if h in (8, 9, 10, 12, 13) or h >= 14:
        d["O0"] = (a, F(1))
    if h == 7:
        d["E1"] = (F(3), F(4, 3))
    if h in (8, 9):
        d["E1"] = (F(25 if h == 8 else 29, 7), F(8, 7))
    if h == 9:
        d["O1"] = (F(17, 4), F(5, 4))
    if h == 10:
        d["E1"] = (F(34, 7), F(15, 14))
        d["E2"] = (F(29, 6), F(7, 6))
    if h >= 12:
        d["E1"] = d["O1"] = (F(2 * (h - 3), 3), F(4, 3))
    return d


def pairs(h):
    if h <= 4:
        return ["B"]
    if h >= 14:
        return ["E0O0", "E1O1"]
    return {
        5: ["E0E0"],
        6: ["E0E0"],
        7: ["E0E0", "E1E1"],
        8: ["E0O0", "E1O0"],
        9: ["E0O0", "E1O0", "E1O1"],
        10: ["E0O0", "E1O0", "E2E2"],
        11: ["E0E0"],
        12: ["E0O0", "E1O0", "E1O1"],
        13: ["E0O0", "E1O0", "E1O1"],
    }[h]


def corners(h):
    """Vertices (extra cells per column, attainable distance per column)."""
    if h <= 4:
        return [(F(2, 3), F(4, 3))] if h == 3 else [(F(5, 7), F(25, 14))]
    d = bands(h)
    out = []
    for key in pairs(h):
        (s, t), (u, v) = d[key[:2]], d[key[2:]]
        x = 1 / (1 / t + 1 / v)
        out.append((x, x * (1 + s / t + u / v)))
    return out


def lines(h):
    pts = corners(h)
    return (
        [(F(0), pts[0][1] / pts[0][0])]
        + [
            (y - x * (v - y) / (u - x), (v - y) / (u - x))
            for (x, y), (u, v) in pairwise(pts)
        ]
        + [(pts[-1][1], F(0))]
    )


def limit(h, w, b):
    return min(d * w + mu * b for d, mu in lines(h))


def tariffs(h):
    """The first and last bounds use harp and haze. These are the extra ones."""
    if h < 5 or h >= 14:
        return []
    out = []
    a = alpha(h - 2)
    e = even(h - 2)
    if e < a:
        out.append((e, e - a, F(0)))
    for d, mu in lines(h)[1:-1]:
        q = min((d - s) / t for k, (s, t) in bands(h).items() if k.startswith("E"))
        p = 1 - mu - q
        if (d, p, q) not in out:
            out.append((d, p, q))
    return out


def verify():
    for h in range(3, 16):
        pts = corners(h)
        bounds = lines(h)
        for i, (x, y) in enumerate(pts):
            assert 0 < x < y < alpha(h)
            for j, (d, mu) in enumerate(bounds):
                assert mu >= 0 and d >= 0 and y <= d + x * mu
                assert (y == d + x * mu) == (i <= j <= i + 1)
        a = alpha(h - 2)
        e = even(h - 2) if h >= 5 else F(0)
        assert bounds[0][1] == 1 + a + e
        assert bounds[-1][0] == (
            F(2 * (h - 2), 3)
            if h >= 11
            else F(
                ["4/3", "25/14", "5/2", "19/6", "11/3", "21/5", "321/67", "65/12"][
                    h - 3
                ]
            )
        )
        for d, p, q in tariffs(h):
            assert p <= q and q >= 0 and p + q <= 1
            assert q * alpha(h) + (1 - q) * alpha(h - 4) <= d
            for k, (s, t) in bands(h).items():
                assert s + (p if k.startswith("O") else q) * t <= d
        print(
            h,
            " ".join(str(x) + "," + str(y) for x, y in pts),
            "|",
            " ".join(str(d) + "W+" + str(mu) + "B" for d, mu in bounds),
        )
    print("Verified all junctions, slopes and fallback inequalities.")


if __name__ == "__main__":
    verify()
