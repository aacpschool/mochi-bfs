"""Finite checks of the sparse column budget, the root inequality and the gluing."""

from collections import Counter
from decimal import Decimal as D
from decimal import localcontext
from random import Random

import examples

# isort: split
from columns import brute, optimum, prepare

from studies.passage.valley.verify import bfs


def audit():
    counts = Counter()

    def test(board, start, goal, exact):
        # A closed column to the right lets us test the last genuine column too.
        h, w = len(board), len(board[0])
        t, before, layers = prepare(board, start, goal)
        v = Counter(i % w for i in t)
        counts["layers"] += 1
        counts["targets"] += len(layers[0][1])
        total = 0
        for x in range(w - 1):
            b = min(4 * (h + 2), 8 * v[x] + v[x - 1] + v[x + 1])
            total += b
            amount, paths, ticks = optimum(x, w, start, t, before, layers)
            if exact:
                assert amount == brute(x, w, start, t, before)
            assert amount <= b and 4 * v[x] <= b
            counts["columns"] += 1
            counts["reduced"] += b < 4 * (h + 2)
            counts["mixed"] += bool(paths and ticks)
            counts["bands"] = max(counts["bands"], paths + ticks)
        assert total <= 10 * len(t)

    for mask in range(1, 1 << 12):
        grid = [
            bytearray([(mask >> (4 * y + x)) & 1 for x in range(4)] + [0])
            for y in range(3)
        ]
        for s in range(12):
            if not mask >> s & 1:
                continue
            start = s + s // 4
            dist, order, _ = bfs(grid, start)
            for d in range(1, dist[order[-1]] + 1):
                test(grid, start, d, True)
    print(
        "Exhaustive 3 x 4: all nonempty positive layers,",
        counts["layers"],
        "cases,",
        counts["columns"],
        "columns.",
    )
    rng = Random(133)
    for _ in range(240):
        h, w = rng.randrange(4, 22), rng.randrange(7, 50)
        grid = [
            bytearray([rng.random() < 0.78 for _ in range(w)] + [0]) for _ in range(h)
        ]
        start = rng.randrange(h * (w + 1))
        start -= int(start % (w + 1) == w)
        grid[start // (w + 1)][start % (w + 1)] = 1
        test(grid, start, None, False)
    assert counts["bands"] >= 3 and counts["mixed"]
    for name, n in sorted(counts.items()):
        print(name, n)


def implicit(width, j):
    # With x = ln g the residual x -> exp(x)+j(x+ln(8/3)) is monotone.
    t = width.ln()
    low, high = D(-2), t.ln() + 1
    c = (D(8) / 3).ln()
    for _ in range(185):
        x = (low + high) / 2
        if x.exp() + j * (x + c) < t:
            low = x
        else:
            high = x
    g = ((low + high) / 2).exp()
    assert abs(g + j * (8 * g / 3).ln() - t) < D("1e-40")
    return g


def numerics():
    with localcontext() as ctx:
        ctx.prec = 62
        print("H ln(X) g ln(X)-g")
        for h, power in [
            (15, 30),
            (55, 500),
            (551, 2000),
            (2401, 5000),
            (10001, 20000),
        ]:
            x = D(power).exp()
            j = (h - 1) // 2
            g = implicit(x, j)
            value = power - g
            assert D(0) < g - implicit(x / 3, j) < D(3).ln()
            assert abs(3 * (value / j).exp() / 8 - g) < D("1e-40")
            print(h, power, round(g, 6), round(value, 6))


if __name__ == "__main__":
    audit()
    examples.check()
    numerics()
