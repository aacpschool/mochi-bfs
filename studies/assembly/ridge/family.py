"""Finite upper certificate for arbitrary binary trees. No floating point."""

from bisect import bisect_right
from collections import defaultdict
from functools import lru_cache
from fractions import Fraction
from heapq import heappop, heappush
from math import gcd

# At least T: the sparse induction replaces the dense table.
T = 8192


def weight(W, B, rho):
    """Return U and the integer-valued function U*(E+F)."""
    assert B < W < 2 * B
    assert 25 * (W - B) >= 16 * (2 * B - W) and 25 * (2 * B - W) >= 32 * (W - B)
    # H maps W to B, 2B to W and 2W to 2B, with the same rule at each scale.
    # S moves even the smallest integer input above the first anchor.
    S = 1 << W.bit_length()
    d, h = 2 * B - W, 2 * (W - B)
    L = d * h // gcd(d, h)
    slopes = (W - B) * L // d, d * L // h
    D = 6 * S * S * L

    @lru_cache(None)
    def integral(x):
        # D * integral from 0 to x of H(t) dt. Work at v=S*x.
        v = S * x
        k = (v // W).bit_length() - 1
        a, c = W << k, B << k
        second = v >= 2 * c
        if second:
            a, c = 2 * c, a
        assert a <= v < 2 * c
        # H(a)=c, H(2c)=a, H(2a)=2c. The two trapezoids from a to 2a
        # have combined area three times the integral from 0 to a.
        origin = (2 * c - a) * (a + c) + 2 * (a - c) * (a + 2 * c)
        return L * (origin + 6 * c * (v - a)) + 3 * slopes[second] * (v - a) ** 2

    p, n = rho.numerator, rho.denominator
    U = 36 * D * n

    def cost(x, y):
        return p * (D * (37 * x * y - 36 * 15) - integral(x) - 2 * integral(y))

    return U, cost


def sparse(band, W, B, rho):
    """Retain E<4. Combine listed sizes and account for all omitted partners."""
    U, cost = weight(W, B, rho)
    limit = 4 * U
    assert rho > Fraction(1, 5)
    # 3600 * U * J(delta). Outside this range J(delta)>4.
    scale = U * rho.numerator // rho.denominator
    charges = [
        (delta, scale * (16 * delta**2 + 1850 * delta + 54032)) for delta in range(-150, 21, 2)
    ]
    best, queue = {}, []
    rows = defaultdict(dict)

    def offer(x, y, f):
        key = x, y
        if key in best:
            if f > best[key]:
                best[key] = f
        elif cost(x, y) - U * f < limit:
            best[key] = f
            heappush(queue, (x * y, x, y))

    def parent(u, v, a, f):
        x, y = 2 * a + 1, (u + v) // 2
        if x * y > 8 * T:  # Smaller parents are covered in full by the dense table.
            offer(x, y, f)

    for (x, y), f in band.items():
        assert T <= x * y <= 8 * T
        offer(x, y, f)
    print("retained from band", len(queue))

    last = 8 * T
    negative = omitted = processed = 0
    while queue:
        area, x, y = heappop(queue)
        if area >= 8 * last:
            break
        processed += 1
        f = best[x, y]
        e = cost(x, y) - U * f
        assert x not in rows[y] and -limit <= e < limit
        for v, g in rows[y + 1].items():
            parent(x, v, y, f + g)
        for u, g in rows[y - 1].items():
            parent(u, x, y - 1, f + g)
        rows[y][x] = f
        if e >= 0:
            continue
        negative += 1
        last = max(area, last)
        # A missing child has E >= 4. It cannot matter unless its sibling
        # has E < 0 and the joining charge leaves their sum below 4.
        for delta, charge in charges:
            if 3600 * e + charge >= 0:
                continue
            for sign in (-1, 1):
                # sign=1 means the listed (x,y) is the left child.
                u, a = x - sign * delta, y + sign
                if u < 11 or a < 9 or 8 * u < 5 * a or 5 * u > 16 * a or u * a < T:
                    continue
                other = (cost(u, a) - limit) // U
                omitted += 1
                parent(x, u, min(y, a), f + other)
    print("processed", processed, "negative", negative, "omitted partner tests", omitted)
    print("last negative area", last)

    return best, last, U, cost


def staircase(records, old, rho, table, last, U, cost):
    """Prove every prefix maximum above the 076 benchmark, through the last record."""
    areas = []
    values = [old]
    for _, w, b, total in records:
        # Between consecutive records an improvement requires a negative child.
        assert (rho - values[-1]) * w * b < 30 * rho
        areas.append(w * b)
        values.append(Fraction(total, 8 * w * b))
    assert 8 * T < areas[0] and areas[-1] < 8 * last
    candidates = set()
    for (x, y), f in table.items():
        if x * y >= 8 * last or cost(x, y) >= U * f:
            continue
        for w in (2 * y - 2, 2 * y, 2 * y + 2):
            for b in (x - 1, x + 1):
                if w >= 12 and b >= 12 and 4 * T <= w * b <= areas[-1]:
                    candidates.add((w, b))

    def ceiling(x, y):
        assert T <= x * y < 8 * last
        if (x, y) in table:
            return table[x, y]
        return (cost(x, y) - 4 * U) // U

    for w, b in candidates:
        # Decompose all eight roots one last time, with B and C fixed.
        total = 2 * sum(
            ceiling(x, y)
            for x in (b - 1, b + 1)
            for y in (w // 2 - 1, w // 2, w // 2, w // 2 + 1)
        )
        assert total <= 8 * w * b * values[bisect_right(areas, w * b)]
    print("candidate packs", len(candidates), "records", len(records))
