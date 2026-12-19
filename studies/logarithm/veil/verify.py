"""Rational enclosures for the uniform factor and the strip bounds."""

from fractions import Fraction
from math import factorial

from interval import Box, L, exp, hull, log, number, root, show

LOW = number(18215557) / 89409760
HIGH = number(5880083169) / 25600000000
C = number(834000) / 3336011
A = hull("0.57789989742616", "0.57789989742617")
B = hull("0.64114506271570", "0.64114506271571")
MINIMUM = 7 * B / 3
V0 = 3 * L / 2
COUNT = 512


def f0(t):
    return log(2 / (1 - exp(-t)))


def f2(t):
    return 2 * log((1 + root(1 + 4 * exp(t / 6) / (1 - exp(-t)))) / 2)


def gap1(t):
    return log(1 + (exp(t / 6) - 1) * (1 - exp(-7 * t / 6)) / 2) / t**2


def gap2(t):
    return (f2(t) - f0(t)) / t**2


def gap3(t):
    return (MINIMUM - f0(t)) / t**2


def check():
    for factor, b in [(8, A), (7, B)]:
        assert (f2(Box(b.lo)) - factor * Box(b.lo) / 3).lo > 0
        assert (f2(Box(b.hi)) - factor * Box(b.hi) / 3).hi < 0
    assert (MINIMUM - 2 * L).lo > 0 and (V0 - L).lo > 0
    assert (LOW / C - number("0.81")).lo > 0 and (C - HIGH).lo > 0

    # Q_j(t)*(exp(t)-1)-t has one sign. For n>=20 the last coefficient
    # dominates the preceding terms of the opposite sign.
    def coeffs(n):
        q = {
            0: Fraction(1),
            1: Fraction(-1, 2),
            2: Fraction(1, 12),
            4: Fraction(-1, 720),
            6: Fraction(1, 30240),
        }
        return {k: v * factorial(n) / factorial(n - k) for k, v in q.items() if k < n}

    for n in range(1, 21):
        q = coeffs(n)
        assert sum(v for k, v in q.items() if k <= 4) <= int(n == 1) <= sum(q.values())
    q = coeffs(20)
    assert -q[4] >= q[0] + q[2] and q[6] >= -q[4] - q[1]


class Part:
    """Suffix sums of midpoint cells. Recompute just the first, partial cell."""

    def __init__(self, a, b, function, second):
        self.x = [a + (b - a) * i / COUNT for i in range(COUNT + 1)]
        self.function = function
        self.second = second
        self.tail = [number(0)] * (COUNT + 1)
        for i in reversed(range(COUNT)):
            self.tail[i] = self.tail[i + 1] + self.cell(self.x[i], self.x[i + 1])

    def cell(self, a, b):
        h = b - a
        assert h.lo > 0
        return (h * self.function((a + b) / 2)).widen(self.second * h**3 / 24)

    def after(self, g):
        if g.hi <= self.x[0].lo:
            return self.tail[0]
        if g.lo >= self.x[-1].hi:
            return number(0)
        i = next(i for i, t in enumerate(self.x) if t.lo > g.hi)
        assert i > 0 and self.x[i - 1].hi < g.lo
        return self.cell(g, self.x[i]) + self.tail[i]


def correction(square):
    # Factor independent of gamma, including the part between L and v0.
    eps = 1 - square / C
    end = 7 * B / 8 * (1 + root(1 - 16 * eps / 7))
    assert (end - B).lo > 0
    return (
        log(V0 / (end - eps * B))
        + 3 * ((MINIMUM - 2 * L) * (1 / L - 1 / V0) + MINIMUM * (1 / V0 - 1 / end)) / 4
    )


def gamma(c):
    assert (3 - c * L).lo > 0
    a = number("0.01").lo
    b = L.hi

    def test(x):
        return f0(Box(x)) - 4 * Box(x) / 3 - 2 / c

    assert test(a).lo > 0 and test(b).hi < 0
    while b - a > 10**8:
        mid = (a + b) // 2
        v = test(mid)
        if v.lo > 0:
            a = mid
        elif v.hi < 0:
            b = mid
        else:
            break
    assert b - a <= 10**8
    return Box(a, b)


def construction(g):
    # Integral from g to log 2 of 1/(t*(exp(t)-1)).
    lo = 1 / g - 1 / L - log(L / g) / 2 + (L - g) / 12 - (L**3 - g**3) / 2160
    hi = lo + (L**5 - g**5) / 151200
    return (g / V0) * exp(-3 * hull(lo, hi) / 4)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O.")
    check()
    parts = [
        Part(number(0), A, gap1, 1),
        Part(A, B, gap2, 1000),
        Part(B, L, gap3, 1000),
    ]
    total = sum(s.tail[0] for s in parts)
    print("midpoints per piece", COUNT)
    print("integral", show(total, 10, lower=True), show(total, 10))
    rel = correction(LOW)
    absolute = correction(HIGH)
    for name, offset in [("retention", rel), ("density", absolute)]:
        factor = exp(offset + 3 * total / 4)
        print(name, "factor", show(factor, 9, lower=True), show(factor, 9))
        if name == "retention":
            assert factor.hi < number("1.23486").lo
            print("guaranteed share %", show(100 / factor, 6, lower=True))
        else:
            assert factor.hi < number("1.15052").lo
    print("c gamma_low retention_low% retention_high% density_low% density_high%")
    for i in range(5, 44):
        c = number(i) / 10
        g = gamma(c)
        rem = sum(s.after(g) for s in parts)
        k = construction(g)
        y = k * exp(rel + 3 * rem / 4)
        z = k * HIGH * exp(absolute + 3 * rem / 4)
        assert k.lo > 0 and k.hi < y.lo and (k * LOW).hi < z.lo
        if i == 10:
            assert z.hi < number("0.00864").lo
        print(
            f"{i // 10}.{i % 10}",
            show(g, 10, lower=True),
            show(100 * k, 12, lower=True),
            show(100 * y, 12),
            show(100 * k * LOW, 12, lower=True),
            show(100 * z, 12),
        )


if __name__ == "__main__":
    main()
