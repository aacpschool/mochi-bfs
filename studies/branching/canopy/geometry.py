"""Independent checks of the span and overlap estimates on small lattice squares."""

from itertools import combinations_with_replacement, product


def shapes(s, t):
    cells = {}
    for i, j in product(range(s - t + 1), repeat=2):
        cells[i, j] = sum(1 << (s * (i + a) + j + b) for a, b in product(range(t), repeat=2))
    distinct = set()
    for (i, j), (a, b) in combinations_with_replacement(cells, 2):
        mask = cells[i, j] | cells[a, b]
        w, h = abs(i - a) + t, abs(j - b) + t
        distinct.add((max(w, h), min(w, h), mask, mask.bit_count()))
    return sorted(distinct)


def check(s, t):
    count = 0
    for first, second in combinations_with_replacement(shapes(s, t), 2):
        u, short_a, a, x = first
        v, short_b, b, y = second
        e = (a & b).bit_count()
        z = x + y - e
        assert e >= max(0, 2 * t - s) ** 2
        m = u * u + v * v - max(0, u + v - s) ** 2
        assert z <= m - min(v, s - u) * (v - short_b)
        assert z <= m - min(u, s - v) * (u - short_a)
        # Twice the guaranteed width, in grid units.
        i = max(0, min(2 * (u + t - s), 4 * t - u - v))
        j = max(0, min(2 * (v + t - s), 4 * t - u - v))
        if i * j > 4 * e:
            assert 2 * i * (m - z) >= (s - u) * (i * j - 4 * e)
            assert 2 * j * (m - z) >= (s - v) * (i * j - 4 * e)
        h = max(0, u + t - s)
        bw = min(2 * (u + v - s), 2 * t + u - s)
        bh = min(2 * (u + short_b - s), 2 * t + u - s)
        assert 2 * (u * u + e - x) >= h * (bw + bh - 2 * h)
        count += 1
    return count


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    total = sum(check(s, t) for s in range(1, 8) for t in range(1, s + 1))
    print("Verified", total, "pairs of unions, each with at most two leaf squares.")
