"""Finite upper certificate for arbitrary binary trees. No floating point."""

from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from heapq import heappop, heappush
from math import gcd

# At most Z: keep distance and flags for promising states.
# At least T: the sparse induction replaces the dense table.
Z = 6000
T = 8192


def dense(seeds):
    """Compute upper scores on T <= XY <= 8T, in order of increasing XY."""
    best = {}
    coarse = {}
    detailed = defaultdict(dict)
    queue = []
    rows = defaultdict(list)

    def offer(x, y, f, detail=None):
        key = x, y
        if key not in best:
            heappush(queue, (x * y, x, y))
            best[key] = f
        else:
            best[key] = max(best[key], f)
        if x * y <= Z:
            if detail is None or 507 * x * y - 2500 * f > 5000:
                coarse[key] = max(coarse.get(key, 0), f)
            else:
                # Given X,Y, the only remaining data are B,D and five flags.
                table = detailed[key]
                table[detail] = max(table.get(detail, 0), f)

    for w, b, c, d, f, flags in seeds:
        x, y = w + 1, (b + c + 2) // 2
        assert x * y <= Z and x >= 11 and y >= 9 and 5 * y <= 8 * x and 5 * x <= 16 * y
        h = sum(bit << k for k, bit in enumerate(flags))
        offer(x, y, f, (b, d, h))

    def ports(table, shift):
        by_distance = defaultdict(list)
        for (b, d, h), f in table.items():
            u = b + shift
            for e in (-4, -2, 0):
                if e != -4 or h & 2:
                    by_distance[d + u + e].append((u, e, h, f))
        return by_distance

    def pair(u, v, a):
        # Children (u,a) and (v,a+1).
        x, y = 2 * a + 1, (u + v) // 2
        if x * y > 8 * T:
            return
        left, right = (u, a), (v, a + 1)
        if x * y > Z:
            offer(x, y, best[left] + best[right])
            return
        if left in coarse:
            offer(x, y, coarse[left] + best[right])
        if right in coarse:
            offer(x, y, best[left] + coarse[right])
        if left not in detailed or right not in detailed:
            return
        A, B = ports(detailed[left], 2), ports(detailed[right], 0)
        for d in A.keys() & B.keys():
            for s, l, h, f in A[d]:
                for t, r, j, g in B[d]:
                    q = max(s + l, t + r)
                    if q > s + 2 or q > t + 2 or q > s and not h & 1 or q > t and not j & 1:
                        continue
                    if s == t and l == r == 0:
                        continue
                    # No other stem test, even the gap restriction is dropped.
                    bits = (j & 4) >> 2 | (h & 4) >> 1 | (h & 24) >> 1 | (j & 16)
                    offer(x, y, f + g, (u - 1, d, bits))

    while queue:
        _, x, y = heappop(queue)
        for v in rows[y + 1]:
            pair(x, v, y)
        for u in rows[y - 1]:
            pair(u, x, y - 1)
        rows[y].append(x)

    band = {key: f for key, f in best.items() if key[0] * key[1] >= T}
    print("detailed", sum(map(len, detailed.values())), "sizes", len(best), "band", len(band))
    return band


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


def bound(seeds, records, old):
    _, W, B, total = records[-1]
    rho = Fraction(total, 8 * W * B) + Fraction(1, 10**108)
    result = sparse(dense(seeds), W, B, rho)
    staircase(records, old, rho, *result)
    return rho
