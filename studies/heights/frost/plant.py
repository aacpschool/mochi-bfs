"""Connect one corner-rooted board to an induced path. Coordinates are (x,y)."""

import json
from argparse import ArgumentParser
from collections import deque
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable assertions")

TABLE = [
    [39, 38, 37, 39, 38, 40],
    [38, 35, 35, 35, 38, 38],
    [37, 35, 33, 40, 38, 36],
    [39, 35, 40, 39, 38, 40],
    [38, 38, 38, 38, 38, 38],
    [40, 38, 36, 40, 38, 36],
]
PLANTS = json.loads(Path(__file__).with_name("plants.json").read_text())


def latest(h, w):
    assert min(h, w) >= 33
    n = 2 * (h * w - h - w) + TABLE[h % 6][w % 6]
    assert n % 3 == 0
    return n // 3


def neighbors(p):
    x, y = p
    return (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)


def bfs(opened, root):
    assert root in opened
    queue = deque([root])
    d = {root: 0}
    while queue:
        u = queue.popleft()
        for v in neighbors(u):
            if v in opened and v not in d:
                d[v] = d[u] + 1
                queue.append(v)
    return d


def zig(h, w, m=0):
    """Delete m pairs of diagonals. Return the path in order, far end first."""
    a, b = w - 5, h - 5
    assert m >= 0 and m % 2 == 0 and min(a, b) >= 3 * m + 5
    n = (a + b) // 3

    def end(j, side):
        d = 3 * j
        if side == 0:
            return ("T", d + 1) if d < a else ("R", d - a)
        return ("L", d + 1) if d < b else ("B", d - b)

    def extend(f, i, k):
        return {"T": (i, -k), "L": (-k, i), "R": (a + k, i), "B": (i, b + k)}[f]

    core = {
        (x, y)
        for x in range(a + 1)
        for y in range(b + 1)
        if x + y >= 3 * m and (x + y) % 3 != 2
    }
    for j in range(m, n):
        side = j % 2
        f, i = end(j, side)
        g, r = end(j + 1, side)
        if g == f:
            t = int(f in ("T", "L"))
            core.update(extend(f, i + u, 1) for u in [0, 2 - t, 3])
            core.update(extend(f, i + t + u, 2) for u in range(3))
        elif r == 1:
            core.add((a, 0) if side == 0 else (0, b))
        elif r == 0:
            core.update(extend(f, i + u, 1) for u in range(3))
        else:
            assert r == 2
            core.update(extend(g, u, 1) for u in range(3))
    for j, side in [(m, 1), (n, n % 2)]:
        f, i = end(j, side)
        core.update(extend(f, i, k) for k in (1, 2))
    cells = {(x + 2, y + 2) for x, y in core}
    assert all(0 <= x < w and 0 <= y < h for x, y in cells)
    walk = [(0, 3 * m + 3)]
    while True:
        adj = cells.intersection(neighbors(walk[-1]))
        if len(walk) > 1:
            adj.remove(walk[-2])
        if not adj:
            break
        (v,) = adj
        walk.append(v)
        assert len(walk) <= len(cells)
    assert len(walk) == len(cells)
    return walk[::-1]


def build(h, w, mode, d, count, rows):
    """Return the prefix, the final board with its local distances, and least k."""
    n = latest(h, w)
    b, a = len(rows), len(rows[0])
    assert all(len(r) == a and set(r) <= set(".#") for r in rows)
    cells = {
        (x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "#"
    }
    dist = bfs(cells, (0, 0))
    assert cells == dist.keys() and sum(t == d for t in dist.values()) == count > 0
    if mode == "t":
        t = a + 1
        assert t % 6 == 0 and all(x + y <= t - 2 for x, y in cells)
        prefix = zig(h, w, t // 3) + [(0, y) for y in range(t + 2, -1, -1)] + [(1, 0)]

        def project(x, y):
            return x + 2, y
    else:
        assert mode == "r" and b <= h
        prefix = [(x + a + 3, y) for x, y in zig(h, w - a - 3)]
        prefix.extend([(a + 2, y) for y in range(3, -1, -1)] + [(a + 1, 0), (a, 0)])

        def project(x, y):
            return a - 1 - x, y

    tail = {project(*u): v for u, v in dist.items() if v <= d}
    k = n - len(prefix) - d - 1
    assert k >= 0
    return prefix, tail, k


def assemble(h, w, plant, k=None):
    prefix, tail, low = build(h, w, *plant)
    k = low if k is None else k
    if not low <= k <= low + len(prefix):
        raise ValueError(f"Use {low} <= k <= {low + len(prefix)} for this example")
    prefix = prefix[k - low :]
    dist = {v: i for i, v in enumerate(prefix)}
    dist.update({v: t + len(prefix) for v, t in tail.items()})
    root = next(v for v, d in dist.items() if not d)
    assert len(dist) == len(prefix) + len(tail) and bfs(dist, root) == dist
    assert max(dist.values()) == latest(h, w) - k - 1
    return dist, len(prefix)


def dump(h, w, dist):
    assert all(0 <= x < w and 0 <= y < h for x, y in dist)
    rows = [
        "".join(
            "." if (x, y) not in dist else "#" if dist[x, y] else "S" for x in range(w)
        )
        for y in range(h)
    ]
    return "\n".join([f"{h} {w}"] + rows)


def shape(plant):
    return (60, 78) if plant[0] == "t" else (33, 90)


def menu():
    print("id  H   W  type  width   min-k   round   score")
    for i, plant in enumerate(PLANTS):
        h, w = shape(plant)
        _, _, k = build(h, w, *plant)
        print(
            f"{i:2} {h:3} {w:3}     {plant[0]}  {len(plant[3][0]):5} {k:7} {latest(h, w) - k:7} {plant[2]:7}"
        )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("id", type=int, choices=range(len(PLANTS)), nargs="?")
    p.add_argument("k", type=int, nargs="?", help="rounds before the latest")
    p.add_argument("--size", type=int, nargs=2, metavar=("H", "W"))
    args = p.parse_args()
    if args.id is None:
        menu()
    else:
        plant = PLANTS[args.id]
        h, w = args.size or shape(plant)
        dist, _ = assemble(h, w, plant, args.k)
        print(dump(h, w, dist))
