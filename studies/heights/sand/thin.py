"""Exact finite version under an extra-cell budget, one and two rows."""

from itertools import product


def score(h, w, d, b):
    if not d:
        return 1
    if h == 1:
        return int(d < w) + int(2 * d < w and b >= d)
    if d == 1:
        return min(w, 3, b + 1)
    u = 2 * d // 3
    widths = [0, u, u + 1]

    def cost(i, j):
        sides = int(i > 0) + int(j > 0)
        forks = int(i == 2) + int(j == 2)
        shared = sides == 2 and (d >= 4 or not forks)
        return d * (sides - 1) + forks - shared

    return max(
        i + j
        for i, j in product(range(3), repeat=2)
        if widths[i] + widths[j] < w and cost(i, j) <= b
    )


def exhaustive(h, w):
    n = h * w
    near = []
    for i in range(n):
        y, x = divmod(i, w)
        near.append(
            sum(1 << k for k in range(n) if abs(k % w - x) + abs(k // w - y) == 1)
        )
    best = [[0] * (n + 1) for _ in range(n + 1)]
    for mask in range(1, 1 << n):
        v = mask.bit_count()
        for root in range((w + 1) // 2):
            live = mask & (1 << root)
            d = 0
            unseen = mask
            while live:
                b = v - d - 1
                assert b >= 0
                best[d][b] = max(best[d][b], live.bit_count())
                unseen ^= live
                nxt = 0
                while live:
                    nxt |= near[(live & -live).bit_length() - 1]
                    live &= live - 1
                live = nxt & unseen
                d += 1
    for d, row in enumerate(best):
        got = 0
        for b, z in enumerate(row):
            got = max(got, z)
            assert got == score(h, w, d, b), (h, w, d, b, got, score(h, w, d, b))


def check():
    for h, m in [(1, 15), (2, 8)]:
        for w in range(1, m + 1):
            exhaustive(h, w)
        print(f"All open-cell budgets in {h} rows through width {m}.")


if __name__ == "__main__":
    check()
