"""Check real drawings and the two ways of cutting an arbitrary shortest-path union."""

from array import array
from collections import Counter
from itertools import product
from random import Random

from family import build, counts

stats = Counter()


def bfs(grid, start=0):
    H, W = len(grid), len(grid[0])
    open_cells = bytearray().join(grid)
    assert open_cells[start]
    dist = array("i", [-1]) * (H * W)
    dist[start] = 0
    order = [start]
    edges = 0
    for i in order:
        for j in neighbors(i, H, W):
            if open_cells[j]:
                edges += 1
                if dist[j] == -1:
                    dist[j] = dist[i] + 1
                    order.append(j)
    return dist, order, edges // 2


def neighbors(i, h, w):
    if i >= w:
        yield i - w
    if i < w * (h - 1):
        yield i + w
    if i % w:
        yield i - 1
    if (i + 1) % w:
        yield i + 1


def union(h, w, dist, order, D):
    """Keep every vertex of every shortest path, including all alternative parents."""
    t = {}
    parent = {}
    for i in reversed(order):
        if dist[i] == D:
            t[i] = 0
        if i not in t:
            continue
        for j in neighbors(i, h, w):
            if 0 <= dist[j] == dist[i] - 1:
                parent[i] = j
                t[j] = t[i] + 1
    return t, parent


def audit(grid, start, dist, order, D, T, split, window=None):
    H, W = len(grid), len(grid[0])
    root = start % W
    t, parent = union(H, W, dist, order, D)
    col = [[] for _ in range(W)]
    edge = [[] for _ in range(W)]
    for i in reversed(t):
        x = i % W
        col[x].append(i)
        if x + 1 < W and i + 1 in t:
            assert abs(t[i] - t[i + 1]) == 1
            edge[x].append(i)
    stats["audits"] += 1
    history = [[] for _ in range(W)]

    def solve(a, b, top, depth):
        if a >= b or top <= 2:
            return
        stats["intervals"] += 1
        stats["depth"] = max(stats["depth"], depth)
        h = H - 2 * depth
        assert h > 0 and not a <= root < b
        cut = 2 if h < 3 else max(2, top // split)
        occupied = set()
        linked = {}
        for x in range(a, b):
            rows = [i // W for i in history[x]]
            assert len(rows) == depth and all(t[i] >= top + 3 for i in history[x])
            assert all(abs(i - j) >= 2 for i, j in zip(sorted(rows), sorted(rows)[1:]))
            assert sum(all(abs(i - j) > 1 for j in rows) for i in range(H)) <= h
            active = [i for i in col[x] if cut <= t[i] <= top]
            if active:
                assert len(active) <= h
                occupied.add(x)
                if h < 3:
                    assert all(t[i] != 0 for i in col[x])
            for i in edge[x]:
                if min(t[i], t[i + 1]) >= cut and max(t[i], t[i + 1]) <= top:
                    linked[x] = i
                    break

        def descend(l, r, y, marks):
            if h < 3 or y < 3 or l >= r:
                return
            for x in range(l, r):
                i = marks[x]
                assert i % W == x and t[i] >= y + 3 and t[i] <= top
                assert i in edge[x] and t[i] > 0 and i != start
                history[x].append(i)
            solve(l, r, y, depth + 1)
            for x in range(l, r):
                history[x].pop()

        def side(l, r, step):
            if l >= r:
                return
            stats["sides"] += 1
            assert r - l <= cut
            marks = {}
            for x in range(l, r - 1):
                d = r - 1 - x if step == 1 else x - l
                candidates = [
                    i for i in edge[x] if d <= t[i] <= cut and t[i + 1] <= cut
                ]
                assert candidates
                marks[x] = candidates[0]
            first = 8
            while first < r - l:
                if step == 1:
                    lo, hi = max(l, r - 2 * first), r - first
                else:
                    lo, hi = l + first, min(r - 1, l + 2 * first)
                descend(lo, hi, first - 4, marks)
                first *= 2

        def gap(l, r):
            # Discover which end a path to the source uses, even with holes in the gap.
            entrance = {}
            left, right = l, r
            for x in range(l, r):
                for i in col[x]:
                    if t[i] > top:
                        continue
                    assert t[i] < cut
                    trace = []
                    j = i
                    while l <= j % W < r and j not in entrance:
                        trace.append(j)
                        j = parent[j]
                    where = entrance.get(j, j % W < l)
                    for v in trace:
                        entrance[v] = where
                    if where:
                        left = max(left, x + 1)
                    else:
                        right = min(right, x)
            side(l, left, 1)
            side(max(left, right), r, -1)
            if h < 3:
                assert sum(any(t[i] == 0 for i in col[x]) for x in range(l, r)) <= 2

        x = a
        while x < b:
            if x not in occupied:
                l = x
                while x < b and x not in occupied:
                    x += 1
                gap(l, x)
                continue
            l = x
            while x < b and x in occupied:
                x += 1
            if a < l and x < b:
                stats["paid"] += 1
                assert 3 * (top - cut + 1) <= 2 * (h + 2) * (x - l) + 2 * h
            else:
                stats["ends"] += 1
            while l < x:
                r = l + 1
                while r < x and r - 1 in linked:
                    r += 1
                if a < l and r < b:
                    assert top - cut + 1 <= h * (r - l)
                stats["chains"] += 1
                descend(l, r - 1, cut - 4, linked)
                l = r

    l, r = window or (0, W)
    solve(l, min(root, r), T, 0)
    solve(max(root + 1, l), r, T, 0)


def check_family():
    checks = 0
    cases = list(
        product(
            (1, 3, 5, 9, 13, 15, 17, 21, 25, 33),
            (2, 6, 24, 56, 128, 624, 1600, 4000),
            (1, 2, 5),
        )
    )
    cases.extend([(15, 2000, 1), (21, 50000, 3)])
    for h, w, m in cases:
        grid, goals = build(h, w, m)
        d, order, e = bfs(grid)
        assert len(order) == sum(map(sum, grid)) == e + 1
        actual = {i for i in order if d[i] == w}
        assert max(d) == w and actual == {x + y * (w + 1) for x, y, _ in goals}
        by_depth = Counter(z for _, _, z in goals)
        assert tuple(by_depth[i] for i in range(h // 2 + 1)) == counts(h, w, m)
        assert len(actual) == len(goals)
        if w >= 128 and m == 2:
            for T in (w, w // 3, 29):
                audit(grid, 0, d, order, w, T, 3)
        checks += 1
    print("drawings", checks)


def independent():
    rng = Random(20261219)
    for _ in range(240):
        h, w = rng.randrange(1, 20), rng.randrange(36, 180)
        grid = [bytearray(rng.random() < 0.74 for _ in range(w)) for _ in range(h)]
        start = rng.randrange(w * h)
        grid[start // w][start % w] = 1
        dist, order, _ = bfs(grid, start)
        far = dist[order[-1]]
        for D in (far, far * 3 // 4):
            for T in (w, max(5, D // 2), 15):
                a = rng.randrange(w // 3)
                b = w - rng.randrange(w // 3)
                audit(grid, start, dist, order, D, T, rng.randrange(2, 6), (a, b))
    print("random boards", 240)


if __name__ == "__main__":
    check_family()
    independent()
    print(*[f"{k}={v}" for k, v in sorted(stats.items())])
    assert stats["paid"] and stats["ends"] and stats["depth"] >= 2
