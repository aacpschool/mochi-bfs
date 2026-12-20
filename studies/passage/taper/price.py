"""Check space and displacement jointly on a half-step line with arbitrary jump durations."""

from functools import lru_cache


def frontier(candidates):
    """Keep both coordinates small. Use half units of motion and quarter units of area."""
    best = []
    for pair in sorted(candidates):
        if not best or pair[1] < best[-1][1]:
            best.append(pair)
    return tuple(best)


def scan(n):
    cap = 2 * n - 2

    @lru_cache(None)
    def options(t, x, lo, hi):
        span = max(abs(x - 2 * lo), abs(x - 2 * (hi - 1)))
        if t < span:
            return ()
        if hi == lo + 1:
            return ((max(3 * t, 4 * span), span),)
        pool = set()
        for mid in range(lo + 1, hi):
            for a, b in options(t, x, lo, mid):
                for c, d in options(t, x, mid, hi):
                    pool.add((a + c, b + d))
        # A single edge can use ANY elapsed time until the next vertex.
        for delta in range(1, t + 1):
            for y in range(max(x - delta, 0), min(x + delta, cap) + 1):
                shift = abs(y - x)
                cost = max(3 * delta, 4 * shift)
                for a, b in options(t - delta, y, lo, hi):
                    pool.add((a + cost, b + shift))
        return frontier(pool)

    pairs = frontier(
        pair
        for t in range(cap + 1)
        for x in range(cap + 1)
        for pair in options(t, x, 0, n)
    )
    states = options.cache_info().currsize
    options.cache_clear()
    falls = []
    for space, motion in pairs:
        assert space >= 4 * motion
        for k in range(2, 50):
            if (k + 2) ** (space - motion) < n ** (6 * n) * k ** (space - 4 * motion):
                # The smaller price without the correction fails. For k<=5,
                # lambda>=log(7/5)>=1/3. Use the exact corrected price.
                falls.append((space, motion, k))
                assert k <= 5
                assert (k + 2) ** space >= n ** (6 * n) * k ** (space - 3 * motion)
    if n == 8:
        assert (98, 22, 2) in falls
    return states, pairs, falls


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    for size in range(2, 13):
        count, points, bad = scan(size)
        print(
            size, count, len(points), len(bad), " ".join(f"{s}/{x}" for s, x in points)
        )
