"""Finite checks for gale.  Use the pair and port drawing routines from twins."""

import sys
from collections import Counter, deque
from fractions import Fraction
from itertools import product
from math import exp, expm1, fsum, isclose, log, log1p
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1].parent / "passage/twins"))
from pair import Pair, Pen, draw_pair
from wire import ports

L = log(2)


def children(height, w, ratio):
    """ratio = exp(-y), chosen rationally to get exact even spans."""
    d = 6 * ((height - 15) // 6) + 3
    unit = Fraction(2 * d + 6, 2 * d + 9)
    x = w * (1 - ratio) / 2
    spans = []
    while x >= 4 * height + 2:
        spans.append(2 * (x // 2) - 4 * height)
        x *= unit * ratio
    tail = 7 * d + 35
    for a, t in reversed(list(enumerate(spans))):
        g = Pair.fit(height, tail)
        assert g.duration == tail + g.width - 20
        assert g.width <= (1 / unit - 1) * tail + 40
        col = w - tail - t - g.width
        assert col > t
        assert col + 20 + g.duration == w - t
        yield a, col, t, g
        tail += 2 * t + g.width + 2
    assert not spans or tail <= w


def layout(height, span, ratios, pitch, drop):
    grid = [bytearray(span + 1) for _ in range(height)]
    targets = set()
    stats = Counter()
    tests = []

    def plan(h, w, i):
        if i == len(ratios):
            return w >= pitch
        groups = []
        for a, x, t, gap in children(h, w, ratios[i]):
            more = plan(h - 2, t, i + 1)
            if more:
                groups.append((a, x, t, gap, more))
        return groups

    def draw(p, w, groups):
        tests.append((p.x, p.y, span - w))
        if groups is True:
            stats["tips"] += 1
            for port in ports(p, w, pitch, drop):
                stats["ports"] += 1
                for x in range(3):
                    for y in range(3):
                        port.spot(x, y)
                    targets.add((port.x + port.sign * x, port.y + 2 - x))
            return
        p.line((0, 0), (max(x + 20 for _, x, *_ in groups), 0))
        for a, x, t, gap, more in groups:
            stats["index"] = max(stats["index"], a)
            stats["pairs"] += 1
            draw_pair(p.shift(x, 0), gap)
            draw(p.shift(x, 2, -1), t, more)
            draw(p.shift(x + gap.width, 2), t, more)

    root = plan(height, span, 0)
    assert root
    draw(Pen(grid), span, root)
    assert len(targets) == stats["ports"] * 3 > 0
    return grid, targets, stats, tests


def audit_board(height, span, ratios, pitch=10, drop=12):
    grid, goals, stats, tests = layout(height, span, ratios, pitch, drop)
    W = span + 1
    q = deque([(0, 0, 0)])
    grid[0][0] = 2
    at = {(x, y): v for x, y, v in tests}
    D = span - pitch + drop + 2
    scored = set()
    while q:
        x, y, v = q.popleft()
        if (x, y) in at:
            assert at.pop((x, y)) == v
        if v == D:
            scored.add((x, y))
        for u, t in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= u < W and 0 <= t < height and grid[t][u] == 1:
                grid[t][u] = 2
                q.append((u, t, v + 1))
    assert scored == goals and not at
    assert all(1 not in row for row in grid)
    print(
        height,
        W,
        len(ratios),
        stats["pairs"],
        stats["index"],
        stats["tips"],
        stats["ports"],
        D,
        len(scored),
    )


def pair_tests():
    values = [
        Fraction(1, 2),
        Fraction(3, 5),
        Fraction(4, 5),
        Fraction(9, 10),
        Fraction(49, 50),
        Fraction(99, 100),
    ]
    groups = 0
    for height, span, value in product(
        range(15, 65, 2), [508, 1594, 4076, 23020, 100008], values
    ):
        groups += len(list(children(height, span, value)))
    print("gap checks", groups)
    print("H W depth pairs max_index tips ports distance score")
    audit_board(19, 1200, values[1:2])
    audit_board(21, 12000, values[3:4])
    audit_board(25, 9216, [values[2], values[1]])
    audit_board(29, 32000, [values[2], values[1], values[0]])
    audit_board(27, 61440, [values[2], values[1]])
    audit_board(31, 156400, [values[2], values[1], values[0]])
    audit_board(35, 93600, [values[1], values[1], values[1], values[0]])
    audit_board(35, 188800, [values[1], values[1], values[0], values[0]])


def test_positive_part():
    # (9): after the common area payment, the sharp constraint among
    # all subsets uses exactly the positive terms of tau - p*r.
    total = 0
    for v in product([None, 0, 1, 2, 3, 9], repeat=5):
        r = [x for x in v if x is not None]
        for tau, p in ((2, 1), (3, 2), (5, 1), (4, 3), (1, 1), (3, 0)):
            best = max(
                tau * sum(mark) - p * sum(x for flag, x in zip(mark, r) if flag)
                for mark in product(range(2), repeat=len(r))
            )
            assert best == sum(max(tau - p * x, 0) for x in r)
            total += 1
    print("subset maxima", total)


def test_payment():
    # Normalize x R' = 1 and psi(t)=1 in (12).
    # u=d(t)*x, v=a/x, w=B'/R'. Raising d(p_beta) to d(t)
    # and replacing the integral by d(t)*a both increase the child.
    total = 0
    crosses = 0
    for m in range(1, 97):
        u = m / 96
        for n, j in product(range(65), range(65)):
            v = n / 64
            w = (1 - u) * j / 64
            gain = expm1(u * v) * w + exp(u * v) * u * (1 - v)
            assert gain <= u + 1e-14
            total += 1
            crosses += 0 < v < 1
    print("payments", total, "strict crossings", crosses)


def moments(H, P):
    """No board allocation. Compare finite sums with their limiting integrals."""
    lo, hi = 0, L
    for _ in range(75):
        g = (lo + hi) / 2
        if log(2 / -expm1(-g)) - 4 * g / 3 > log(P):
            lo = g
        else:
            hi = g
    gamma = (lo + hi) / 2
    wlog = H * log(P) / 2
    heights = range(H - (1 - H % 2), int(H * gamma / L) + 2, -2)
    # Choose a stop of matching odd parity at or above gamma H/L.
    stop = heights[-1] - 2
    assert stop >= H * gamma / L and stop - 2 < H * gamma / L

    def terms(l):
        y = gamma * H / l
        d = 6 * ((l - 15) // 6) + 3
        lam = log1p(3 / (2 * d + 6))
        mean = 1 / expm1(y)
        return log(2 / -expm1(-y)) + y * mean, lam * mean, lam**2 * mean * (mean + 1)

    a, b, c = map(fsum, zip(*(terms(l) for l in heights)))
    assert c < 10 * P**2 / H
    integral = integrate(gamma)
    err = a - wlog + gamma * H / 3
    assert abs(err) < 3 * (1 + log(P))
    dev = b - 0.75 * integral
    assert abs(dev) < 40 * P * (1 + log(P)) / H
    print(H, P, f"{err:.6f}", f"{dev:.6f}", f"{c**0.5:.6f}")


def integrate(g):
    # Polynomial part of 1/(v*(exp(v)-1)), through degree 10.
    def primitive(v):
        return (
            -1 / v
            - 0.5 * log(v)
            + v / 12
            - v**3 / 2160
            + v**5 / 151200
            - v**7 / 8467200
            + v**9 / 431101440
            - 691 * v**11 / (2730 * 479001600 * 11)
        )

    return primitive(L) - primitive(g)


def second_term():
    print("H P entropy_error cost_error cost_sd")
    for H, P in ((10001, 8), (100000, 12), (400001, 16), (800000, 32)):
        moments(H, P)
    print("gamma P scaled_K")
    for g in [1 / 8, 1 / 64, 1 / 512, 1 / 4096, 1 / 65536, 1 / 1048576]:
        p = 2 * exp(-4 * g / 3) / -expm1(-g)
        value = exp(
            log(2 * g / (3 * L)) - 0.75 * integrate(g) + 3 * p / 8 + 5 * log(p) / 8
        )
        print(f"{g:.9f}", f"{p:.6f}", f"{value:.7f}")
    assert isclose(value, 1.95548234, abs_tol=1e-6)


if __name__ == "__main__":
    pair_tests()
    test_positive_part()
    test_payment()
    second_term()
