"""For each tested column, maximize the charge over separated countdown bands."""

from bisect import bisect_right
from collections import Counter
from itertools import groupby
from random import Random

from stop import draw

# isort: split
from studies.passage.valley.verify import bfs, neighbors, union


def prepare(grid, start, goal=None):
    h, w = len(grid), len(grid[0])
    d, order, _ = bfs(list(map(bytearray, grid)), start)
    if goal is None:
        goal = d[order[-1]]
    t, _ = union(h, w, d, order, goal)
    before = {i: [j for j in neighbors(i, h, w) if t.get(j, -2) == t[i] - 1] for i in t}
    layers = []
    for r, layer in groupby((i for i in reversed(order) if i in t), key=t.get):
        layers.append((r, list(layer)))
    return t, before, layers


def optimum(x, w, start, t, before, layers):
    """DP on all directed paths. Each entry is (quarter units, nontrivial paths, marks)."""
    best = [(0, 0, 0)]
    times = [-9]
    last = {}
    for r, layer in layers:
        prior = best[bisect_right(times, r - 3) - 1]
        mark = best[bisect_right(times, r - 4) - 1]
        current = best[-1]
        for i in layer:
            k = i % w
            center = int(k == x)
            # New segment gets a first endpoint bonus. A continuation keeps that bonus.
            value = (prior[0] + center, prior[1], prior[2])
            for j in before[i]:
                value = max(value, last[j])
            amount, paths, ticks = value
            amount += 4 * center + (abs(k - x) == 1)
            last[i] = (amount, paths, ticks)
            if abs(k - x) <= 1:
                current = max(current, (amount + center, paths + 1, ticks))
            if k == x and i != start and i + 1 in t and t[i + 1] == r - 1:
                current = max(current, (mark[0] + 8, mark[1], mark[2] + 1))
            if (
                k == x + 1
                and i - 1 != start
                and i - 1 in t
                and t[i - 1] == r - 1
                and r > 1
            ):
                current = max(current, (mark[0] + 8, mark[1], mark[2] + 1))
        best.append(current)
        times.append(r)
    return best[-1]


def brute(x, w, start, t, before):
    """Enumerate paths and count payments directly at individual cells."""
    offers = Counter()

    def visit(chain, used):
        a = chain[-1]
        value = 0
        for i in chain:
            u, v = i % w, i // w
            value += 4 * (u == x)
            for p, q in ((u, v + 1), (u, v - 1), (u + 1, v), (u - 1, v)):
                if p == x and (p, q) not in used:
                    value += 1
        key = t[a], t[chain[0]]
        offers[key] = max(offers[key], value)
        for j in before[a]:
            visit(chain + [j], used | {(j % w, j // w)})

    for i in t:
        visit([i], {(i % w, i // w)})
        if i % w == x and i != start and t[i] > 0 and i + 1 in t:
            key = min(t[i], t[i + 1]), max(t[i], t[i + 1])
            offers[key] = max(offers[key], 8)

    def choose(r):
        return max(
            [0] + [value + choose(b + 3) for (a, b), value in offers.items() if a >= r]
        )

    return choose(0)


def check():
    tally = Counter()

    def inspect(board, start, goal=None, compare=False, subset=None):
        h, w = len(board), len(board[0])
        t, before, layers = prepare(board, start, goal)
        for x in range(w - 1) if subset is None else subset:
            amount, paths, ticks = optimum(x, w, start, t, before, layers)
            assert amount <= 4 * (h + 2)
            if compare:
                assert amount == brute(x, w, start, t, before)
                tally["brute"] += 1
            tally["columns"] += 1
            tally["mixed"] += bool(paths and ticks)
            tally["multiple bands"] += paths + ticks > 1
            tally["peak bands"] = max(tally["peak bands"], paths + ticks)

    for mask in range(1, 1 << 12):
        b = [[(mask >> (4 * y + x)) & 1 for x in range(4)] for y in range(3)]
        inspect(b, (mask & -mask).bit_length() - 1, compare=True)
    rng = Random(0x110)
    for _ in range(160):
        h, w = rng.randrange(4, 24), rng.randrange(9, 65)
        b = [[rng.random() < 0.75 for _ in range(w)] for _ in range(h)]
        start = rng.randrange(h * w)
        b[start // w][start % w] = True
        inspect(b, start)
    for args in ((19, 2200, 2, 256), (25, 9000, 3, 256)):
        b, D, _, _ = draw(*args)
        inspect(b, 0, D, subset=rng.sample(range(args[1]), 64))
    assert tally["mixed"] and tally["peak bands"] >= 3
    for name, n in sorted(tally.items()):
        print(name, n)


if __name__ == "__main__":
    check()
