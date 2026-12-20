"""Independent checks on small square unions and nested trees (Python 3.10+)."""

from collections import defaultdict
from itertools import combinations_with_replacement as pairs
from itertools import product
from pathlib import Path
from random import Random


def squares(n, side, x0, y0, width):
    for x, y in product(range(width - side + 1), repeat=2):
        yield sum(((1 << side) - 1) << (n * (y0 + y + k) + x0 + x) for k in range(side))


def pairs_inside(n):
    groups = defaultdict(list)
    for a in range(1, n + 1):
        for m in range(1 + a // 2):
            for x, y in product(range(n - a + 1), repeat=2):
                g = squares(n, a - m, x, y, a)
                groups[a, m].extend(u | v for u, v in pairs(g, 2))
    count = tight = 0
    for (b, r), (a, s) in pairs(groups, 2):
        assert a >= b
        d = max(0, a + b - n)
        overlap = min(
            z * w + min(a - z, s) * min(a - w, s) + min(b - z, r) * min(b - w, r)
            for z, w in product((d, b), repeat=2)
        )
        cap = min(a * a + b * b - overlap, a * a + b * b - 2 * r * r - 2 * s * s)
        for u in groups[b, r]:
            for v in groups[a, s]:
                size = (u | v).bit_count()
                assert size <= cap
                count += 1
                tight += size == cap
    return count, tight


def trees():
    H = 10**8
    table = [
        list(map(int, line.split()))
        for line in Path(__file__).with_name("table.txt").read_text().splitlines()
    ]
    rng = Random(118)

    def branch(x, y, s, h, k):
        nonlocal count
        if s == h:
            rows = {j: ((1 << h) - 1) << x for j in range(y, y + h)}
            length = kind = 0
        else:
            rows = {}
            length = 0
            wide = h
            for _ in range(2):
                u = rng.randint(h, s) if k else h
                dx = rng.randint(0, s - u)
                dy = rng.randint(0, s - u)
                parts, cost = branch(x + dx, y + dy, u, h, k - 1)
                for j, line in parts.items():
                    rows[j] = rows.get(j, 0) | line
                length += s - u + cost
                wide = max(wide, u)
            kind = min(16, 32 * (s - wide) // s)
        area = sum(line.bit_count() for line in rows.values())
        count += 1
        for p, f in enumerate(table[kind], 16):
            assert (
                7 * (16 * s - p * h) * area - 64 * h * s * length
            ) * H <= 64 * h * s * s * (f - H)
        excess = 7 * area - 4 * h * length
        assert excess <= 0 or excess**2 <= 49 * h * h * area
        return rows, length

    count = 0
    for h in range(1, 15):
        for _ in range(300):
            branch(0, 0, rng.randint(h, 16 * h), h, rng.randrange(9))
    return count


def main():
    if not __debug__:
        raise RuntimeError("Run without -O.")
    for n in range(1, 8):
        count, tight = pairs_inside(n)
        print("side", n, "unions", count, "tight", tight)
    print("tree nodes", trees())


if __name__ == "__main__":
    main()
