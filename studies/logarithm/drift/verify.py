"""Independent checks of the prefix cuts, countdown accounting and discount."""

from collections import Counter
from itertools import product
from math import exp, expm1, log

from boards import CASES, dimensions, draw, latest

from studies.heights.frost.plant import neighbors


def prefixes():
    total = 0
    tests = 0
    print("id H W D_min D_split D_max two_score two_extra one_score one_extra")
    for i in range(len(CASES)):
        h, w, _, (a, b, c, d) = dimensions(i)
        assert a < b == c - 1 < d < latest(h, w)
        report = []
        for start, end in [(a, b), (c, d)]:
            _, _, full = draw(i, end)
            freq = Counter(full.values())
            # For every possible cut there is exactly one new root.
            # Every later cell still has a geodesic back to this root.
            assert all(freq[k] == 1 for k in range(end - start + 1))
            assert freq[end] > 0 and len(freq) == end + 1
            for v, t in full.items():
                near = [full[u] for u in neighbors(v) if u in full]
                assert all(abs(t - s) == 1 for s in near) and (not t or t - 1 in near)
            fixed = len(full) - end - 1
            remaining = len(full)
            for cut in range(end - start + 1):
                assert remaining - (end - cut) - 1 == fixed
                remaining -= freq[cut]
                total += 1
            report.extend([freq[end], fixed])
            for D in (start, (start + end) // 2):
                _, _, small = draw(i, D)
                cut = end - D
                assert small == {v: t - cut for v, t in full.items() if t >= cut}
            tests += 3
        print(i, h, w, a, c, d, *report)
    print("BFS boards", tests, "distances with a cut", total)


def projection():
    # Doubled prices for a segment of v cells spanning a selected width x.
    total = 0
    for v in range(1, 130):
        for all_x in range(v + 1):
            for x in range(all_x + 1):
                area = max(3 * v, 2 * (v + all_x))
                used = max(3 * v, 2 * (v + x))
                assert used <= area <= 4 * v and used <= 3 * v + x
                total += 1
    print("selected crossings", total)


def payments():
    # Normalize R'=1. Let a=d(t)*tau/R', y=t*r/tau, u the extra slack.
    # -log q <= a*u. B' and c*B*' can be chosen independently.
    positive = 0
    base = 0
    delayed = 0
    for i, j, k, l, m in product(range(1, 25), range(5), range(53), range(9), range(9)):
        a = i / 72
        u = j / 64
        y = k / 32
        B = (1 - a * (1 + u)) * l / 8
        C = m / 8
        # U_J/psi(t) - c*q*B*_J, rounded upward in the exponential.
        after = exp(a * (1 - y)) * min(B, C)
        cost = C * exp(-a * u)
        assert after - cost <= a * max(0, 1 + u - y) + 1e-14
        positive += after > cost + 1e-14
        delayed += y >= 1 and after > cost + 1e-14
        base += 1
    assert positive and delayed
    print("discount tests", base, "positive", positive, "including t' >= t", delayed)


def price(lam):
    """Solve chord (1) in the range where the first branch starts at u_0."""
    d = lam / 3

    def residual(p):
        theta = p + d
        F = theta + lam
        u = theta
        v = expm1(-lam)
        for k in range(1, 30):
            u = min(F - u, theta + (d - u) / 3)
            if k == 1:
                assert u == lam or abs(u - lam) < 1e-13
            else:
                v += exp(-(lam + u + (k - 1) * F) / 2)
        return v

    lo, hi = log(1 / lam), log(4 / lam)
    assert residual(lo) > 0 > residual(hi)
    for _ in range(52):
        x = (lo + hi) / 2
        if residual(x) > 0:
            lo = x
        else:
            hi = x
    return (lo + hi) / 2


def inverse(t):
    lo, hi = exp(-t), 3 * exp(-t)
    for _ in range(52):
        y = (lo + hi) / 2
        if price(y) > t:
            lo = y
        else:
            hi = y
    return (lo + hi) / 2


def slopes():
    count = 0
    print("P min(c - paid) min(cut - effective) max(relative price error)")
    for P in (256, 1024, 4096, 65536, 1048576):
        z = log(P)
        ca, cb, err = [], [], []
        for h in (-1 / z, 0, 0.25, 0.5, 1):
            t = z + h
            v = inverse(t)
            d = 3 / (4 * v)
            assert P / 4 <= d <= 2 * P
            err.append(abs(v * exp(t) / 2 - 1))
            for delta in (P ** (-0.25), 1 / z**0.5, 0.9):
                u = delta / (100 * (z + 1))
                p = t / (1 + u) - 2 / P
                lam = inverse(p)
                ca.append(1 + delta - (1 + u) * lam / v)
                cb.append(t / (1 + u) - p - lam / 3)
                count += 1
        assert min(ca) > 0 and min(cb) > 0
        print(P, f"{min(ca):.7f}", f"{min(cb):.7g}", f"{max(err):.7g}")
    print("prices", count)
    assert 8345 * 119822 < 10**9 and 5563 * 3 * 119822 < 2 * 10**9


if __name__ == "__main__":
    prefixes()
    projection()
    payments()
    slopes()
