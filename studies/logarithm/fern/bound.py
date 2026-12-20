"""Certify the prices and the integral in the two-coordinate estimate.

Binary floating point only proposes an integer rounding of a series root.
Both neighboring lattice points are checked with directed integer arithmetic.
"""

import sys
from math import ceil as guess_up
from math import exp as guess_exp
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "weir"))

sys.path.append(str(Path(__file__).resolve().parents[1] / "veil"))
from interval import Box, L, U, ceil, exp, number, show
from lower import V0, check, construction, f0, gamma
from verify import HIGH, START, C, D, integral, neg_half, q_integral

if not __debug__:
    raise RuntimeError("Enable assertions")

# The final eight-board certificate in 099 G.
LOW = number(152101483873019) / 746282024851584
N = 3072
UNIT = U // 10**9


def proposal(x, y):
    # y=lambda*u, lambda-2d=(x+4y)/3
    lo = x
    hi = 7.0
    for _ in range(52):
        b = (lo + hi) / 2
        u = b
        r = guess_exp(-(b + x) / 2)
        w = guess_exp(-x / 2)
        s = 0
        for _ in range(50):
            u = min(b + x - u, b + (x + 4 * y - 3 * u) / 9)
            s += w * guess_exp(-u / 2)
            w *= r
        if s > 1:
            lo = b
        else:
            hi = b
    return guess_up(hi * 10**9) * UNIT


def down(z):
    # Lower bound on exp(-z/(2U)), in units of 1/U. See weir section 6.3.
    assert 0 <= z <= 8 * U
    a = ceil(z, 8)
    t = U
    for j in range(27, 0, -1):
        t = U + ceil(t * a, j * U)
    t += 1
    t = ceil(t * t, U)
    t = ceil(t * t, U)
    return U * U // t


def series(x, y, b, upper):
    assert 0 < x < L.lo and 0 <= 2 * y <= x and b >= x
    fn = neg_half if upper else down
    w = fn(x)
    r = fn(x + b)
    s = 0
    a = z = b
    for _ in range(62):
        a, z = (
            min(b + x - z, b + (x + 4 * y - 3 * z) // 9),
            min(b + x - a, b + ceil(x + 4 * y - 3 * a, 9)),
        )
        if upper:
            s += ceil(w * neg_half(a), U)
            w = ceil(w * r, U)
        else:
            s += w * down(z) // U
            w = w * r // U
    return s + ceil(w * U, U - r) if upper else s


def price(x, y):
    b = proposal(x / U, y / U)
    assert series(x, y, b, True) < U
    assert series(x, y, b - UNIT, False) > U
    return Box(x + b)


def scale(x, u):
    h = u**2 / (4 * (1 + 2 * u))
    return x * (1 + h)


def knots():
    pivot = number("0.18")
    for i in range(N):
        x = U * N**3 // (4 * N - 3 * i) ** 3
        if x >= L.lo:
            break
        # Propose the end values of lambda*u. The lines between the ends
        # are certified below, without assuming a shape for this polynomial.
        r = Box(max(0, x - pivot.lo)) / (L - pivot)
        y = (Box(x) * (6 * r**3 + 3 * r**7 + r**22) / 20).lo
        u = Box(y) / Box(x)
        if x == START.lo:
            assert not y
            F = f0(START) + START**2 / 16
        else:
            F = price(x, y)
        yield Box(x), u, scale(Box(x), u), F
    yield L, number(1) / 2, 33 * L / 32, 2 * L


def slope(x, u, w, F, z, v, t, B):
    """Verify (11) at the tighter, right-hand end of a linear interval."""
    assert x.hi < z.lo and u.hi <= v.lo and w.hi < t.lo and F.lo > B.hi
    if v.hi == 0:
        return
    # At lambda=z, d = lambda * du/dlambda is smallest and u largest.
    d = x * (v - u) / (z - x)
    s = v / (2 * (1 + 2 * v))
    h = v * s / 2
    rate = (1 + (F - B) / ((t - w) * D)) * (1 + h + s * (1 - 2 * s) * d)
    assert (d * (1 - 2 * s) * (1 - s)).lo >= (2 * v * rate).hi


class Curve:
    def __init__(self):
        self.points = list(knots())
        self.pre = number(5) / 11
        self.rows = []
        # weir, section 6.2 gives a pointwise bound as well.
        assert (f0(START) - 8 * START / 3).lo > 0
        assert (number(5) / 81 + (number(7) / 72 - number(5) / 81) * START / 2).hi < (
            number(1) / 16
        ).lo
        area = number(0)
        for i in reversed(range(len(self.points))):
            x, u, w, F = self.points[i]
            if i + 1 < len(self.points):
                z, v, t, B = self.points[i + 1]
                slope(x, u, w, F, z, v, t, B)
                area += integral(w, t, F, B)
                assert (F - D * x * (1 + u)).lo > 0
            self.rows.append((w, F - D * w, area))
        self.net = area + START / 16 - q_integral()
        self.factor = exp(self.pre + self.net / D)

    def upper(self, s):
        if (s - 5 * L / 8).hi <= 0:
            return 1 - s / (2 * L)
        assert (s - 5 * L / 8).lo > 0
        # Any point on this grid gives a valid upper bound.
        w, _, a = min(self.rows, key=lambda row: abs(row[1].lo - s.lo))
        return w / V0 * exp(self.pre + (a - s / w) / D)


def loss(r):
    return 3 * C / (C + 2 * r)


def main():
    check()
    cv = Curve()
    print("grid points", len(cv.rows), "certified prices", len(cv.rows) - 2)
    print("integral saving", show(-cv.net, 9, lower=True))
    print("factor vs local constant", show(cv.factor, 9))
    print("retention factor", show(cv.factor * loss(LOW), 9))
    print("density factor", show(cv.factor * loss(HIGH), 9))
    print("guaranteed share %", show(100 / (cv.factor * loss(LOW)), 7, lower=True))
    assert cv.factor.hi < number("1.02806").lo
    assert (cv.factor * loss(LOW)).hi < number("1.17247").lo
    assert (cv.factor * loss(HIGH)).hi < number("1.08692").lo
    assert (100 / number("1.17247")).lo > number("85.29").hi
    print("c K_low% Phi_upper% density_low% density_upper%")
    for i in list(range(5, 44)) + [44, 45, 46, 47, 48, 49, 50, 60, 100]:
        c = number(i) / 10
        s = 2 / c
        if (s - 2 * L / 3).hi <= 0:
            low = 1 - s / (2 * L)
        else:
            low = construction(gamma(c))
        phi = cv.upper(s)
        assert low.lo > 0 and low.lo <= phi.hi
        high = HIGH * loss(HIGH) * phi
        if i == 10:
            assert (high * 100).hi < number("0.820589").lo
        print(
            f"{i // 10}.{i % 10}",
            show(100 * low, 12, lower=True),
            show(100 * phi, 12),
            show(100 * LOW * low, 12, lower=True),
            show(100 * high, 12),
        )


if __name__ == "__main__":
    main()
