"""Audit the cuts and the compression on actual shortest paths with a left-hand source."""

from collections import Counter, defaultdict
from itertools import pairwise
from random import Random

from four import bfs, board

stats = Counter()


def audit(grid, source, goal=None):
    d, parent = bfs(grid, source)
    if goal is None:
        goal = max(d.values())
    h = len(grid)
    assert source[0] == 0 and h >= 3
    stats["boards"] += 1
    goals = sorted(p for p, v in d.items() if v == goal)
    R = goals[-1][0]
    if R <= 1:
        return

    def t(p):
        return goal - d[p]

    def r(p):
        return R - p[0]

    def early(p):
        return 25 * h * t(p) >= r(p)

    def back(p):
        out = [p]
        while p in parent:
            p = parent[p]
            out.append(p)
        return out

    trace = back(goals[-1])[::-1]
    left = max(i for i, p in enumerate(trace) if p[0] == 0)
    right = next(i for i, p in enumerate(trace) if i > left and p[0] == R)
    P = trace[left : right + 1]
    marked = {(x, y + k) for x, y in P for k in (-1, 0, 1)}
    crossings = defaultdict(list)
    for a, b in pairwise(P):
        if a[0] != b[0]:
            crossings[min(a[0], b[0])].append(a[1])
    assert all(len(crossings[x]) % 2 for x in range(R))
    for ys in crossings.values():
        z = sorted(ys)
        assert all(y - x >= 2 for x, y in pairwise(z))
    bad = {x for x, ys in crossings.items() if len(ys) > 1}
    stats["repeated cuts"] += len(bad)
    arms = []
    hot = set()
    for g in goals:
        if g in marked:
            continue
        path = [g]
        while path[-1] not in marked and 0 < path[-1][0] < R:
            path.append(parent[path[-1]])
        if path[-1] not in marked:
            continue
        path.reverse()
        prefix = [p for p in path if early(p)]
        assert prefix == path[: len(prefix)]
        if len({p[0] for p in prefix}) <= 1:
            assert r(g) <= 6 * h + 6
            continue
        for a, b in pairwise(prefix):
            if a[0] != b[0]:
                x = min(a[0], b[0])
                assert all(abs(y - a[1]) >= 2 for y in crossings[x])
                hot.add(x)
        arms.append((path, prefix))
    bad |= hot
    where = {}
    for i in sorted(bad):
        if i - 1 in bad:
            lo = where[i][0]
        else:
            lo = i
        where[i] = where[i + 1] = [lo, i + 1]
    for i in sorted(bad, reverse=True):
        where[i] = where[i + 1]

    # A flood from the top determines which half is translated.
    top = {(x, 0) for x in range(R + 1)} - set(P)
    todo = list(top)
    wall = set(P)
    for x, y in todo:
        for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            a, b = q
            if 0 <= a <= R and 0 <= b < h and q not in top and q not in wall:
                top.add(q)
                todo.append(q)

    # The top flood may not reach pockets when P touches the top. Recompute the side
    # by the parity of crossings just to the right of a vertex, or to the left at R.
    def above(p):
        x, y = p
        return sum(z < y for z in crossings[min(x, R - 1)]) % 2 == 0

    far = {(x, y) for x in range(R + 1) for y in range(h)} - marked
    far -= {(x + u, y) for x, y in P for u in (-1, 1)}
    compressed = {(x, y): (x, y if above((x, y)) else y - 2) for x, y in far}
    assert all(above(p) for p in top & far)
    assert all(0 <= y < h - 2 for x, y in compressed.values())
    image = {b: a for a, b in compressed.items()}
    assert len(image) == len(far)
    for (x, y), (u, v) in compressed.items():
        for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            assert ((x + i, y + j) in far) == ((u + i, v + j) in image)
            if (u + i, v + j) in image:
                assert image[u + i, v + j] == (x + i, y + j)
    stats["translated points"] += sum(p != q for p, q in compressed.items())
    groups = defaultdict(dict)
    for path, pref in arms:
        L, U = where[path[0][0]]
        assert all(L <= x <= U for x, y in pref)
        stats["with high edges"] += 1
        x = path[-1][0]
        if L <= x <= U:
            continue
        if min(L, R - U) == 0:
            continue
        side = 1 if x > U else -1
        exits = [
            k
            for k, (a, b) in enumerate(pairwise(path))
            if L <= a[0] <= U and not L <= b[0] <= U
        ]
        first, last = exits[0], exits[-1]
        if R - U >= 25 * h:
            assert path[first][0] == (U if side == 1 else L)
            assert set(path[last + 1 :]) <= far
            stats["late tails"] += 1
        if path[first][0] != (U if side == 1 else L):
            continue
        groups[L, U][side] = path[: first + 1]
    for (a, b), sides in groups.items():
        main = [p for p in P if a <= p[0] <= b]
        assert main[0][0] == a and main[-1][0] == b
        small = [bytearray(b - a + 1) for _ in range(h)]
        for chain in [main, *sides.values()]:
            for x, y in chain:
                small[y][x - a] = 1
        local, _ = bfs(small, (0, main[0][1]))
        assert len(local) == sum(map(sum, small))
        m = len(main) - 1
        assert local[b - a, main[-1][1]] == m
        for side, path in sides.items():
            x, y = path[-1]
            assert abs(y - main[0 if side == -1 else -1][1]) >= 2
            assert 0 <= local[x - a, y] - (t(main[0]) - t(path[-1])) <= 2
            assert t(path[-1]) <= (R - a) / (25 * h) + 2
        stats["two exits" if len(sides) == 2 else "one exit"] += 1


def triple(n):
    # The main path crosses n-1 different cuts three times.
    g = [bytearray(n + 4) for _ in range(8)]
    for i in range(n + 1):
        g[0][i] = 1
    for i in range(1, n + 1):
        g[2][i] = 1
    for i in range(1, n + 4):
        g[4][i] = 1
    g[1][n] = g[3][1] = 1
    return g


def double(n):
    c = 4 * n
    D = c + 4 + 3 * n
    g = [bytearray(D + 1) for _ in range(5)]
    g[0][:] = b"\1" * (D + 1)
    g[1][c] = g[3][c - n] = 1
    for i in range(c - n, c + 1):
        g[2][i] = 1
    for i in range(c - 3 * n, c + n + 1):
        g[4][i] = 1
    return g


if __name__ == "__main__":
    for mask in range(1, 1 << 15, 2):
        grid = [[(mask >> (5 * y + x)) & 1 for x in range(5)] for y in range(3)]
        audit(grid, (0, 0))
    rng = Random(0x112)
    for _ in range(480):
        h = rng.randrange(3, 12)
        w = rng.randrange(12, 103)
        grid = [[rng.random() < 0.78 for _ in range(w)] for _ in range(h)]
        source = 0, rng.randrange(h)
        grid[source[1]][0] = 1
        audit(grid, source)
    for n in [64, 256, 1024, 4096]:
        audit(board(n)[0], (0, 0))
        audit(double(n), (0, 0))
        audit(triple(n), (0, 0))
        audit(triple(n)[::-1], (0, 7))
    assert all(
        stats[k]
        for k in (
            "two exits",
            "one exit",
            "late tails",
            "repeated cuts",
            "translated points",
        )
    )
    for k, v in sorted(stats.items()):
        print(k, v)
