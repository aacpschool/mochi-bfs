"""An integer upper bound. Binary floats serve only to propose candidate prices."""

from functools import lru_cache
from math import ceil as up
from math import exp as guess_exp

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "veil"))
from interval import Box, L, U, ceil, exp, log, number, show
from lower import V0, check, construction, f0, gamma

LOW = number(18215557) / 89409760
HIGH = number(5880083169) / 25600000000
C = number(834000) / 3336011
D = number(4) / 3
START = number(1) / 64
N = 2048


def propose(x):
    lo = x / 3
    hi = 6.0
    for _ in range(42):
        b = (lo + hi) / 2
        r = guess_exp(-(x + b) / 2)
        w = guess_exp(-x / 2)
        u = b
        mass = 0.0
        for _ in range(54):
            u = min(b + x - u, b + (x / 3 - u) / 3)
            mass += w * guess_exp(-u / 2)
            w *= r
        if mass > 1:
            lo = b
        else:
            hi = b
    return up(hi * 10**10) + 1


def neg_half(a):
    """Upper bound on exp(-a/(2U)), scaled by U."""
    assert 0 <= a <= 8 * U
    t = a // 8
    n = U
    for i in range(27, 0, -1):
        n = U + t * n // (i * U)
    n = n * n // U
    n = n * n // U
    return ceil(U * U, n)


def anchor(x, b):
    """Bounds on both sides of the defining series, in units of U."""
    assert 0 < x <= V0.lo and x <= 3 * b

    def lower(a):
        # exp(-a/(2U)) >= 1/exp(a/(2U)). Use an upper Taylor bound.
        assert 0 <= a <= 8 * U
        t = ceil(a, 8)
        v = U
        for i in range(27, 0, -1):
            v = U + ceil(t * v, i * U)
        v += 1
        v = ceil(v * v, U)
        v = ceil(v * v, U)
        return U * U // v

    u = v = b
    w = neg_half(x)
    r = neg_half(b + x)
    z = lower(x)
    s = lower(b + x)
    assert r < U
    h = k = 0
    for _ in range(55):
        u, v = (
            min(b + x - v, b + (x - 3 * v) // 9),
            min(b + x - u, b + ceil(x - 3 * u, 9)),
        )
        h += ceil(w * neg_half(u), U)
        k += z * lower(v) // U
        w = ceil(w * r, U)
        z = z * s // U
    return k, h + ceil(w * U, U - r)


@lru_cache(None)
def cost(x):
    y = propose(x / U)
    a, b = (y - 3) * 10**16, y * 10**16
    assert anchor(x, b)[1] < U
    assert anchor(x, a)[0] > U
    return Box(x + a, x + b)


def integral(a, b, fa, fb):
    """Integral of the chord through the two endpoint values, with weight 1/t²."""
    assert a.hi < b.lo
    m = (fb - fa) / (b - a)
    return (fa - m * a) * (1 / a - 1 / b) + m * log(b / a)


def q_integral():
    # Integration by parts, with the same polynomial bounds as lower.construction.
    v = START
    j = 1 / v - 1 / L - log(L / v) / 2 + (L - v) / 12 - (L**3 - v**3) / 2160
    j = Box(j.lo, (j + (L**5 - v**5) / 151200).hi)
    return f0(v) / v - 2 * L / V0 - j


class Bound:
    def __init__(self, beta, square):
        b = number(beta)
        self.b = b
        self.f = cost(b.lo)
        e = 1 - square / C
        self.den = self.f - D * e * b
        self.p = self.f - D * b
        self.mu = D * b / self.den
        self.pre = self.f / (D * b) - 1
        assert 0 < self.p.lo and self.mu.hi < U
        points = [U * N**3 // (4 * N - 3 * i) ** 3 for i in range(N)]
        points = [x for x in points if x < b.lo] + [b.lo]
        assert points[0] == START.lo
        cells = [Box(x) for x in points]
        self.rows = []
        area = number(0)
        for i in reversed(range(len(cells))):
            x = cells[i]
            f = cost(x.lo)
            if x.lo != b.lo:
                y = cells[i + 1]
                area += integral(x, y, f, cost(y.lo))
            self.rows.append((x, f - D * x, area))
        # 121, section 4. y <= lambda/2 and all terms other than
        # the first have total normalized mass y.
        small = 5 * START / 81 + (number(7) / 72 - number(5) / 81) * START**2 / 4
        self.error = area - q_integral() + small
        self.factor = D * V0 / self.den * exp(self.pre + self.error / D)

    def upper(self, s):
        if s.hi < self.p.lo:
            return (self.f - s) / self.den
        assert s.lo > self.p.hi
        # Every g <= beta gives an upper bound. Select a grid point close
        # to the inverse. No accuracy assumption about this choice is needed.
        j = min(range(len(self.rows)), key=lambda i: abs(self.rows[i][1].lo - s.lo))
        assert j + 1 < len(self.rows)
        g, _p, area = self.rows[j]
        return D * g / self.den * exp(self.pre + (area - s / g) / D)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O.")
    check()
    assert 0 < LOW.lo < HIGH.lo < C.lo
    assert (f0(START) - 8 * START / 3).lo > 0
    rel = Bound("0.634152", LOW)
    absolute = Bound("0.711", HIGH)
    print("distinct prices checked", cost.cache_info().currsize)
    for name, B in [("retention", rel), ("density", absolute)]:
        print(
            name,
            "beta",
            show(B.b, 6),
            "F",
            show(B.f, 9, lower=True),
            show(B.f, 9),
            "cells",
            len(B.rows) - 1,
        )
        print("factor at most", show(B.factor, 9))
    assert rel.factor.hi < number("1.19822").lo
    assert absolute.factor.hi < number("1.12215").lo
    assert (100 / rel.factor).lo > number("83.45").hi
    print("guaranteed share %", show(100 / rel.factor, 6, lower=True))
    print("c retention_low% retention_high% density_low% density_high%")
    for i in range(5, 44):
        c = number(i) / 10
        s = 2 / c
        k = construction(gamma(c))
        y = rel.upper(s)
        z = HIGH * absolute.upper(s)
        assert k.lo > 0 and k.hi < y.lo and (k * LOW).hi < z.lo
        if i == 10:
            assert z.hi < number("0.00847172").lo
        print(
            f"{i // 10}.{i % 10}",
            show(100 * k, 12, lower=True),
            show(100 * y, 12),
            show(100 * k * LOW, 12, lower=True),
            show(100 * z, 12),
        )


if __name__ == "__main__":
    main()
