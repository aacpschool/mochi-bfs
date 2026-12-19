"""Integer check of the construction integral, as in veil."""

from fractions import Fraction
from math import factorial

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "veil"))
from interval import Box, L, exp, hull, log, number

V0 = 3 * L / 2


def f0(t):
    return log(2 / (1 - exp(-t)))


def check():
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
