"""Finite tests of the one-dimensional synchronization inequality. No solver needed."""

from fractions import Fraction as F
from functools import lru_cache
from math import ceil, log


def frontier(candidates):
    """Keep every undominated (length, displacement) pair, both in half units."""
    best = []
    for pair in sorted(candidates):
        if not best or pair[1] < best[-1][1]:
            best.append(pair)
    return best


def scan(n):
    """Ordered trees with n ports on the half-step grid in [0,n-1], time <= n-1."""
    width = 2 * n - 1

    @lru_cache(None)
    def options(t, x, lo, hi):
        if max(abs(x - 2 * lo), abs(x - 2 * (hi - 1))) > t:
            return ()
        if t == 0:
            assert hi == lo + 1 and x == lo * 2
            return ((0, 0),)
        candidates = set()
        for y in range(max(x - 1, 0), min(x + 2, width)):
            for length, motion in options(t - 1, y, lo, hi):
                candidates.add((length + 1, motion + abs(y - x)))
        for mid in range(lo + 1, hi):
            for a, b in options(t, x, lo, mid):
                for c, d in options(t, x, mid, hi):
                    candidates.add((a + c, b + d))
        return frontier(candidates)

    pairs = frontier(
        pair for t in range(width) for x in range(width) for pair in options(t, x, 0, n)
    )
    options.cache_clear()
    # theta=log(k), lambda=log((k+2)/k). Exponentiate twice the inequality.
    for length, motion in pairs:
        for k in range(2, 50):
            assert (k + 2) ** length >= n ** (2 * n) * k ** (length - motion)
    if n & (n - 1) == 0:
        exact = n * (n.bit_length() - 1)
        assert pairs[0] == (exact, exact)
    return pairs


def ternary(n, k):
    """Draw the continuous tree using exact rationals. Keep half-integer port centers."""
    a, b = F(1, k + 2), F(k, k + 2)
    assert 2 * a + b == 1 and k >= 2
    found = []

    def point(left, length, rev):
        return left + (a if rev else 1 - a) * length, (1 - a) * length

    def descend(left, length, rev):
        x, t = point(left, length, rev)
        if length <= 1:
            i = ceil(left - F(1, 2))
            end = i + F(1, 2)
            assert left <= end
            if end < left + length:
                found.append(i)
                assert abs(x - end) <= t
                return t, abs(x - end)
            return None
        # The middle vertex waits at x. Its two children point toward x.
        small, large = a * length, b * length
        trunk = (left + (2 * small if rev else 0), large, rev)
        cross = [(x - small, small, False), (x, small, True)]
        moves = []
        for l, span, side in [trunk, *cross]:
            y, u = point(l, span, side)
            dt = t - u if span == large else small - u
            assert dt == abs(y - x)
            moves.append(dt)
        assert sum(moves) == 2 * small and t - small == large
        long_branch = descend(*trunk)
        branch = [descend(*child) for child in cross]
        if long_branch is None and all(r is None for r in branch):
            return None
        total = large if any(r is not None for r in branch) else F(0)
        motion = F(0)
        for segment, used in zip(moves, [long_branch, *branch]):
            if used is not None:
                total += segment + used[0]
                motion += segment + used[1]
        return total, motion

    total, motion = descend(F(0), F(n), False)
    assert sorted(found) == list(range(n))
    return total, motion


def report():
    for n in range(2, 13):
        pairs = scan(n)
        row = " ".join(f"{length}/{motion}" for length, motion in pairs)
        yield f"ports {n} half-steps {row}"
    for k in (2, 3, 5, 10):
        for n in (8, 64, 512, 4096):
            total, motion = ternary(n, k)
            # This table illustrates convergence. The bounds are proved in the article.
            price = log(1 + 2 / k) * float(total) + log(k) * float(motion)
            yield (
                f"k {k} ports {n} X/L {float(motion / total):.6f}"
                f" excess-per-port {price / n - log(n):.6f}"
            )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    for line in report():
        print(line)
