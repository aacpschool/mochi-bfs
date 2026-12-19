"""Verify the strip bounds with rational operations and outward-rounded logarithms."""

from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
C = F(834000, 3336011)
LO = F(18215557, 89409760)
HI = F(5880083169, 25600000000)
SCALE = 10**22


@lru_cache(None)
def log_upper(x):
    assert x >= 1
    if x > 2:
        return log_upper(x / 2) + log_upper(F(2))
    t = (x - 1) / (x + 1)
    assert 0 <= t <= F(1, 3)
    terms = 25
    val = 2 * sum(t ** (2 * i + 1) / (2 * i + 1) for i in range(terms))
    tail = 2 * t ** (2 * terms + 1) / ((2 * terms + 1) * (1 - t * t))
    return F(-(-(val + tail) * SCALE // 1), SCALE)


def upper(c, k, r):
    assert c > 0 and k >= 2 and LO <= r <= HI < C
    theta = log_upper(k)
    lam = log_upper(1 + 2 / k)
    assert theta >= lam > 0
    a = (theta + lam) / 2
    b = 2 * lam / 3
    return min(F(1), max(b, a - 1 / c) / (a - b * (1 - r / C)))


def percent_up(r):
    x = -(-r * 10**8 // 1)
    return f"{x // 10**6}.{x % 10**6:06d}"


def main():
    if not __debug__:
        raise SystemExit("Please enable assertions")
    assert 0 < 1 - HI / C < 1 - LO / C < F(3, 14)
    assert 3 * C * HI / (C + 2 * HI) < F(163299142742, 653427113213)
    c0 = F("8.1776")
    c1 = F("8.9577")
    assert HI * upper(c0, F(2), HI) < F("0.2")
    assert HI * upper(c1, F(2), HI) < LO
    print("c retention% density%")
    prev = F(0)
    seen = set()
    for line in (HERE / "prices.txt").read_text().splitlines():
        c, k1, k2 = map(F, line.split())
        assert c > prev
        prev = c
        seen.add(c)
        ratio = upper(c, k1, LO)
        absolute = HI * upper(c, k2, HI)
        if c <= c0:
            assert F(percent_up(absolute)) < 20
        if c <= c1:
            assert F(percent_up(absolute)) / 100 < LO
        print(line.split()[0], percent_up(ratio), percent_up(absolute))
    assert len(seen) == 126 and {c0, c1} <= seen


if __name__ == "__main__":
    main()
