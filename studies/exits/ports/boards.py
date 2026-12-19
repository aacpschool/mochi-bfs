"""Check the physical boards, directly in the slanted coordinates."""

from itertools import product

from problem import HERE, board, early, near, ports


def decode(c, text):
    pts = [(i, j) for i in range(1, 42) for j in range(-29, c) if (i - j) % 2 == 0]
    assert len(text) == (len(pts) + 3) // 4
    bits = format(int(text, 16), f"0{len(pts)}b")
    assert len(bits) == len(pts)
    return {p for p, b in zip(pts, bits) if b == "1"}


def reach(c, p):
    entry = {(1, -1), (2, 0)}
    assert p - board(c) == entry
    queue = [(0, 0)]
    dist = {(0, 0): 0}
    for u in queue:
        for v in (near(u) & p) - dist.keys():
            queue.append(v)
            dist[v] = dist[u] + 1
    assert len(dist) == len(p) + 1
    return dist


def measure(c, mask, p, d):
    dist = reach(c, p)
    assert d == max(dist.values()) and d % 2
    cut = d - 17
    assert all(dist[q] < cut for q in early(c))
    assert ports(c, mask) == {q for q in dist if dist[q] == cut}
    f = sum(r == d for r in dist.values())
    m = sum(r >= cut and r % 2 == 0 for r in dist.values())
    return f, m


def read():
    items = {}
    for line in (HERE / "boards.txt").read_text().splitlines():
        c, mask, d, bits = line.split()
        key = int(c), int(mask)
        assert key not in items
        items[key] = (int(d), bits)
    assert set(items) == set(product((30, 32), range(1, 16)))
    return items


def check(scores):
    rows = read()
    for (c, mask), (d, bits) in sorted(rows.items()):
        assert d == (55 if c == 30 else 53)
        p = decode(c, bits)
        assert scores[c, mask] == measure(c, mask, p, d)
    slow = (HERE / "slow.txt").read_text().strip()
    assert scores[32, 15] == measure(32, 15, decode(32, slow), 55)
    print("boards", len(rows), "extra", 1)


def cross(scores):
    # Optional cross-check against the 222 physical boards of ash.
    import importlib.util
    import sys

    from compare import coverage

    name = HERE.parent / "ash" / "verify.py"
    spec = importlib.util.spec_from_file_location("ash_boards", name)
    ash = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = ash
    spec.loader.exec_module(ash)
    n = 0
    for f, _, d, _, _, (_, _, c, p) in ash.boards():
        x, m = measure(c, 15, p, d)
        assert x == f == scores[c, 15][0] and m >= scores[c, 15][1]
        g = coverage(c, d, p)
        split = tuple(g[m] for m in (1, 2, 4, 8))
        assert split == ((64, 67, 77, 64) if c == 30 else (64, 67, 82, 68))
        assert sum(split) == x
        n += 1
    assert n == 222
    print("ash", n)
