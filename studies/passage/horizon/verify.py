"""Check the strip bounds from rational inputs. No floating point or logarithm library."""

from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
U = F(163299142742, 653427113213)
B = F(80215354091, 54279252040) + 1 / (2 * U)
LO = F(18215557, 89409760)
HI = F(5880083169, 25600000000)
SCALE = 10**14
PERCENT = 10**8


def floor(x):
    return x.numerator // x.denominator


def ceil(x):
    return -floor(-x)


@lru_cache(None)
def logarithm(x):
    assert x >= 1
    if x > 2:
        small = logarithm(x / 2)
        base = logarithm(F(2))
        return small[0] + base[0], small[1] + base[1]
    z = (x - 1) / (x + 1)
    assert 0 <= z <= F(1, 3)
    terms = 20
    total = 2 * sum(z ** (2 * i + 1) / (2 * i + 1) for i in range(terms))
    tail = 2 * z ** (2 * terms + 1) / ((2 * terms + 1) * (1 - z * z))
    return F(floor(total * SCALE), SCALE), F(ceil((total + tail) * SCALE), SCALE)


def bound(c, k, share, r):
    assert c > 0 and k >= 2 and 0 <= share <= 1
    # Larger prices preserve the necessary inequality since both costs are nonnegative.
    theta = logarithm(k)[1]
    lam = logarithm(1 + 2 / k)[1]
    w = lam * share
    p = w + 2 * (lam - w) / 3
    q = w / U + 2 * (lam - w) * B / 3
    y = max(F(0), (theta - w) / 2 - 1 / c)
    return (p + y) / (1 / c + y + q * r)


def percent(x):
    return f"{x // 10**6}.{x % 10**6:06d}"


def results():
    lines = (HERE / "prices.txt").read_text().splitlines()
    previous = F(0)
    for row in lines:
        c, k1, share1, k2, share2 = map(F, row.split())
        assert c > previous
        previous = c
        retained = max(F(0), 1 - 1 / (c * logarithm(F(2))[0]))
        ratio = min(F(1), bound(c, k1, share1, LO))
        absolute = min(HI, HI * bound(c, k2, share2, HI))
        assert retained <= ratio and LO * retained <= absolute
        if c <= F("7.2212"):
            assert ceil(absolute * PERCENT) < 20_000_000
        if c <= F("7.86"):
            assert ceil(absolute * PERCENT) < LO * PERCENT
        low = floor(PERCENT * LO * retained)
        high = ceil(PERCENT * absolute)
        yield (
            row.split()[0],
            floor(PERCENT * retained),
            ceil(PERCENT * ratio),
            low,
            high,
        )


def main():
    if not __debug__:
        raise SystemExit("Enable assertions.")
    rows = list(results())
    assert len(rows) == 123
    for c, *values in rows:
        print(c, *(percent(t) for t in values))


if __name__ == "__main__":
    main()
