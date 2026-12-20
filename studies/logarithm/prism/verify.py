"""Regression tests for the analytic bounds, not a numerical proof over real trees."""

from decimal import Decimal as D
from decimal import localcontext
from fractions import Fraction as Q
from functools import lru_cache
from math import exp, expm1, log, log1p

L = log(2)


def prices(t):
    """Return F1,F2,F3. The displacement coefficient is F-4t/3."""
    r = exp(t / 6)
    j = 1 / -expm1(-t)
    return (
        log1p((r + exp(-7 * t / 6)) * j),
        2 * log((1 + (1 + 4 * r * j) ** 0.5) / 2),
        2 * log1p(r),
    )


def cut(index):
    a, b = 0.55, L
    for _ in range(60):
        t = (a + b) / 2
        if prices(t)[index] > (8 - index) * t / 3:
            a = t
        else:
            b = t
    return (a + b) / 2


FIRST, LAST = cut(0), cut(1)


def coefficients(t):
    i = int(t > FIRST) + int(t > LAST)
    a = prices(t)[i] - t
    d = t / 3
    p = a - d
    if i == 2:
        return a, p, [(a, 0.0), (p, d / 2)]
    base = a + log(-expm1(-t))
    if i == 1:
        return a, p, [(a, 0.0), (p, base - (p - t) / 2), (t, base)]
    return (
        a,
        p,
        [
            (a, 0.0),
            (p, log1p(exp(-p)) - log(exp(t) - exp(-a))),
            (t + d, base - d / 2),
            (t, base),
        ],
    )


def fork_tests(ts):
    """Check both sides of 1/2, also when the parent is beyond its interval."""
    count = 0
    for t in ts:
        a, p, lines = coefficients(t)
        d = t / 3
        small = [(s, b) for s, b in lines if s <= p + 1e-13]
        A = next(b for s, b in lines if s == p)
        assert 0 < p < a
        for s, b in lines:
            if s <= t + d + 1e-13:
                assert log1p(exp(A - d)) - t + (t + d - s) / 2 <= b + 1e-11
            if s >= t + d - 1e-13 and t <= LAST:
                v = a + t - s
                J = next(c for h, c in small if abs(h - v) < 1e-12)
                assert J >= A - 1e-12
                assert log(exp(-t) + exp(J - s)) <= b + 1e-11
        # This also tests the motion of the children. Optimize the value of an
        # affine envelope minus the displacement price by testing every corner.
        xs = [0, 0.5, 1]
        for s, b in lines:
            for m, c in lines:
                if abs(s - m) > 1e-10:
                    x = (c - b) / (s - m)
                    if 0 < x < 0.5:
                        xs.extend([x, 1 - x])

        def potential(x, lines=lines):
            return min(s * min(x, 1 - x) + b for s, b in lines)

        test_points = [(x, potential(x)) for x in xs]

        def child(x, w, price, test_points=test_points):
            return max(
                [w * potential(x / w)]
                + [w * f - price * abs(w * y - x) for y, f in test_points]
            )

        for i in range(1, 23):
            q = i / 23
            entropy = -q * log(q) - (1 - q) * log1p(-q)
            for j in range(-5, 2 * i + 1):
                z = j / 46
                x, y = (a, p) if z <= 0.5 else (p, a)
                left = child(1 - z, 1 - q, x)
                right = child(z, q, y)
                assert (
                    entropy + left + right <= t * max(1 - z, z) + potential(z) + 1e-10
                )
                count += 1
    return count


def discrete(m):
    """DP on half-unit positions and times. Returns (4A,2X) in ordinary units."""
    end = 2 * m - 2

    @lru_cache(None)
    def visit(lo, hi, x, time):
        if max(abs(x - 2 * lo), abs(x - 2 * hi)) > time:
            return ()
        choices = {}

        def add(cost, shift):
            choices[cost] = min(choices.get(cost, 10**9), shift)

        if lo == hi:
            dist = abs(x - 2 * lo)
            add(max(3 * time, 4 * dist), dist)
        else:
            for s in range(lo, hi):
                for a, b in visit(lo, s, x, time):
                    for c, d in visit(s + 1, hi, x, time):
                        add(a + c, b + d)
            for dt in range(1, time + 1):
                for y in range(max(x - dt, 0), min(x + dt, end) + 1):
                    dx = abs(y - x)
                    for a, b in visit(lo, hi, y, time - dt):
                        add(a + max(3 * dt, 4 * dx), b + dx)
        best = 10**9
        result = []
        for k, v in sorted(choices.items()):
            if v < best:
                result.append((k, v))
                best = v
        return tuple(result)

    pairs = set()
    for x in range(end + 1):
        for t in range(end + 1):
            pairs.update(visit(0, m - 1, x, t))
    visit.cache_clear()
    return sorted(
        (a, b)
        for a, b in pairs
        if all(c > a or d > b or (c, d) == (a, b) for c, d in pairs)
    )


def modified(k):
    """One split on a unit interval with lambda=log(1+2/k)."""
    a = Q(1, k + 2)
    b = 1 - 2 * a
    source = 1 - a
    split = a + a * a / 3
    total = shift = 0
    for start, x, t, y in [
        (source, source, source * b, source * b),
        (source, source, split, source),
        (split, source, source * a, b + source * a),
        (split, source, source * a, source + a * a),
    ]:
        dt = start - t
        dx = abs(x - y)
        assert dt >= dx
        total += max(3 * dt / 2, 2 * dx)
        shift += dx
    assert total == Q(3, 2) + a - a * a / 2 and shift == 2 * a
    # Exponents of exp(lambda), exp(theta) in the old, uncorrected inequality.
    assert 2 * total / 3 - shift / 3 == 1 - a * a / 3
    return total, shift


def high_precision():
    with localcontext() as ctx:
        ctx.prec = 65
        for mult, start in [(8, "0.57789989742616"), (7, "0.64114506271570")]:
            for sign in [0, 1]:
                t = D(start) + sign * D("1e-14")
                y = (t * D(mult) / 6).exp()
                lhs = (y * y - y) * (1 - (-t).exp())
                rhs = (t / 6).exp()
                assert (lhs > rhs) == bool(sign)
            print("bracket", mult, start, D(start) + D("1e-14"))


def main():
    if not __debug__:
        raise SystemExit("Enable assertions")
    high_precision()
    for i, t in enumerate([FIRST, LAST]):
        assert abs(prices(t)[i] - prices(t)[i + 1]) < 1e-14
    ts = [L * i / 256 for i in range(1, 257)] + [FIRST, LAST, FIRST + 1e-9, LAST + 1e-9]
    print("prices", len(ts), "fork comparisons", fork_tests(ts))
    total = 0
    for n in range(2, 13):
        points = discrete(n)
        if n == 8:
            assert (98, 22) in points
        for t in ts:
            _, p, _ = coefficients(t)
            assert min(t * a / 6 + p * b / 2 for a, b in points) >= n * log(n) - 1e-10
            total += len(points)
        print("terminals", n, "Pareto", len(points))
    print("finite checks", total)
    for k in range(2, 1003):
        A, X = modified(k)
        t = log1p(2 / k)
        _, p, _ = coefficients(t)
        base = log(k) - t / 3
        increment = t / (6 * (k + 2))
        assert increment <= p - base + 1e-13
        assert p - base < min(t / 3, t * t)
        if k in (2, 3, 4, 8, 16, 32, 64, 128, 256, 512, 1000):
            print(
                "ratio",
                k,
                "A",
                A,
                "X",
                X,
                f"correction {increment:.10f} {p - base:.10f}",
            )
    print("rational splits", 1001)


if __name__ == "__main__":
    main()
