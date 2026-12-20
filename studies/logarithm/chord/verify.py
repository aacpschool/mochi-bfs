"""The series, a sharp tree, finite checks and exact rational price brackets."""

from fractions import Fraction as Q
from functools import lru_cache
from math import exp, log, log1p

LIMIT = 1.5 * log(2)


def slopes(lam, theta, n):
    d = lam / 3
    u = theta
    yield u
    for _ in range(n):
        u = min(theta + lam - u, theta + (d - u) / 3)
        yield u


def mass(lam, theta, n=96):
    it = slopes(lam, theta, n)
    next(it)
    r = exp(-(lam + theta) / 2)
    w = exp(-lam / 2)
    total = 0
    for u in it:
        total += w * exp(-u / 2)
        w *= r
    return total


def price(lam):
    assert 0 < lam <= LIMIT
    lo = lam / 3
    hi = max(1.0, -log(lam) + 4)
    assert mass(lam, hi) < 1
    for _ in range(58):
        theta = (lo + hi) / 2
        if mass(lam, theta) > 1:
            lo = theta
        else:
            hi = theta
    return hi


# Integer bounds for exp(-x), scaled by S. Evaluate the positive series
# at the two outward roundings of x/32. The tail after k=39 for y<=1
# is below 2/40! < 1/S. Restore the range and take the reciprocal.
S = 10**38


def ceil(a, b):
    return -(-a // b)


def neg(x):
    assert 0 <= x <= 32
    a = x.numerator * S
    b = 32 * x.denominator
    y = a // b
    z = ceil(a, b)
    l = h = S
    for i in range(39, 0, -1):
        l = S + l * y // (i * S)
        h = S + ceil(h * z, i * S)
    h += 1
    for _ in range(5):
        l = l * l // S
        h = ceil(h * h, S)
    return S * S // h, ceil(S * S, l)


def bounds(lam, theta, n=108):
    assert theta >= lam / 3
    it = slopes(lam, theta, n)
    next(it)
    rl, rh = neg((theta + lam) / 2)
    assert rh < S
    a, b = neg(lam / 2)
    lo = hi = 0
    for u in it:
        c, d = neg(u / 2)
        lo += a * c // S
        hi += ceil(b * d, S)
        a = a * rl // S
        b = ceil(b * rh, S)
    return lo, hi + ceil(b * S, S - rh)


def bracket(lam):
    t = 10**12
    k = int(price(float(lam)) * t)
    a, b = k - 10000, k + 10000
    while a + 1 < b:
        m = (a + b) // 2
        if bounds(lam, Q(m, t))[0] > S:
            a = m
        else:
            b = m
    assert bounds(lam, Q(a, t))[0] > S > bounds(lam, Q(b, t))[1]
    return a, b


def tree(lam, theta, n=200):
    u = list(slopes(lam, theta, n))
    g = [max(0.0, v - theta + lam / 3) for v in u[1:]]
    a = [0.0] * (n + 1)
    q, z = [0.0] * n, [0.0] * (n + 1)
    # Backwards recurrence with a dummy tail. Used for sampling, not brackets.
    a[n] = 1
    for i in range(n - 1, -1, -1):
        term = exp(-u[i] - g[i]) * a[i + 1]
        a[i] = exp(g[i] - lam) + term
        q[i] = term / a[i]
        r = q[i] * (1 - z[i + 1])
        z[i] = (1 + r) / 3 if g[i] > 0 else r
    assert abs(a[0] - 1) < 2e-12
    return list(zip(u, g, map(log, a), q, z))


def entropy(q):
    return -q * log(q) - (1 - q) * log1p(-q)


def fee(lam, theta, t, x):
    return 2 * lam / 3 * max(1.5 * t, t + x) + (theta - lam / 3) * x


def check(lam, theta):
    data = tree(lam, theta)
    z0 = data[0][-1]
    count = 0
    for i, (u, g, j, q, z) in enumerate(data[:64]):
        v, _, h, _, y = data[i + 1]
        b = 1 - q
        assert 0 < q <= 0.5 + 1e-12 and 0 < z <= 0.5 + 1e-12
        left = 1 - z - b * (1 - z0)
        right = z - q * (1 - y)
        time = 1 - z - q * (1 - y)
        assert min(left, right, time - right) > -1e-12
        assert min(abs(time - 2 * right), abs(right)) < 1e-12
        f = fee(lam, theta, left, left) + fee(lam, theta, time, right)
        # Add lambda times time for the node potential, so edge
        # payments in this test telescope without terminal corrections.
        lhs = (
            entropy(q)
            + b * (theta * z0 - lam * (1 - z0))
            + q * (v * y + h - lam * (1 - y))
        )
        lhs -= u * z + j - lam * (1 - z)
        assert abs(lhs - f) < 3e-12
        count += 1
    return count


def finite(m):
    """Keep Pareto pairs (4A,2X) on a half-unit grid."""
    end = 2 * (m - 1)

    @lru_cache(None)
    def dp(lo, hi, x, t):
        if max(x - lo * 2, hi * 2 - x) > t:
            return ()
        choices = {}

        def add(cost, shift):
            choices[cost] = min(choices.get(cost, 10**9), shift)

        if lo == hi:
            dx = abs(x - 2 * lo)
            add(max(3 * t, 2 * (t + dx)), dx)
        else:
            for cut in range(lo, hi):
                for a, b in dp(lo, cut, x, t):
                    for c, d in dp(cut + 1, hi, x, t):
                        add(a + c, b + d)
            for s in range(1, t + 1):
                for y in range(max(0, x - s), min(end, x + s) + 1):
                    dx = abs(y - x)
                    for a, b in dp(lo, hi, y, t - s):
                        add(a + max(3 * s, 2 * (s + dx)), b + dx)
        return pareto(choices.items())

    out = pareto(
        {p for x in range(end + 1) for t in range(end + 1) for p in dp(0, m - 1, x, t)}
    )
    dp.cache_clear()
    return out


def pareto(pairs):
    best = 10**9
    ans = []
    for a, b in sorted(pairs):
        if b < best:
            best = b
            ans.append((a, b))
    return tuple(ans)


def main():
    print("lambda theta_lo*10^12 theta_hi*10^12")
    for s in [
        "0.000001",
        "0.001",
        "0.01",
        "0.1",
        "0.2",
        "0.3",
        "0.4",
        "0.5",
        "0.54",
        "0.57",
        "0.58",
        "0.6",
        "0.62",
        "0.64",
        "0.66",
        "0.69",
        "0.7",
        "0.8",
        "0.9",
        "1",
        "1.0397",
    ]:
        print(s, *bracket(Q(s)))
    grid = [LIMIT * i / 512 for i in range(1, 513)] + [log(2), 1.0e-6]
    prices = [(t, price(t)) for t in grid]
    print("unit splits", sum(check(*pair) for pair in prices))
    print("m (4A,2X)")
    count = 0
    for m in range(2, 13):
        pairs = finite(m)
        print(m, " ".join(f"{a}/{b}" for a, b in pairs))
        for lam, theta in prices:
            for a, b in pairs:
                assert a * lam / 6 + b * (theta - lam / 3) / 2 >= m * log(m) - 1e-10
                count += 1
    print("finite checks", count)


if __name__ == "__main__":
    main()
