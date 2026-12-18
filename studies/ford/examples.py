"""Independent four-neighbour BFS. Each board is 29 little-endian row masks."""

from collections import deque
from functools import lru_cache
from itertools import product
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable assertions")

ROOT = Path(__file__).resolve().parent
ROWS = [[(i, j) for j in range(-19, 20) if (i - j) % 2 == 0] for i in range(1, 30)]
EARLY = {(i, 0) for i in range(2, 16, 2)} | {(16, -2), (14, 2)}
TRUNK = EARLY | {(16, -4), (14, 4)}
ROOTS = {(16, -6), (14, 6)}
FACES = {p for row in ROWS[::2] for p in row if p[0] > 1 or p[1] > 2}


def near(v):
    i, j = v
    return {(i + a, j + b) for a, b in product((-1, 1), repeat=2)}


def diagram(p):
    return "".join("".join("#" if v in p else "." for v in row) + "\n" for row in ROWS)


def pack(p):
    return "".join("%05x" % sum(1 << i for i, v in enumerate(row) if v in p) for row in ROWS)


def unpack(code):
    p = {
        v
        for i, row in enumerate(ROWS)
        for j, v in enumerate(row)
        if int(code[5 * i : 5 * i + 5], 16) >> j & 1
    }
    assert pack(p) == code
    return p


def bfs(p):
    assert {z for z in p if z[0] <= 2 and z[1] <= 2} == {(1, -1), (2, 0)}
    assert all(0 < i < 30 and abs(j) < 20 and (i - j) % 2 == 0 for i, j in p)
    cells = {((i + j) // 2, (i - j) // 2) for i, j in p}
    dist = {(0, 0): 0}
    todo = deque(dist)
    while todo:
        x, y = todo.popleft()
        for z in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if z in cells and z not in dist:
                dist[z] = dist[x, y] + 1
                todo.append(z)
    assert len(dist) == len(p) + 1 and max(dist.values()) == 37
    d = {(x + y, x - y): v for (x, y), v in dist.items()}
    assert all(d[v] < 18 for v in EARLY)
    layers = [set() for _ in range(38)]
    for v, t in d.items():
        layers[t].add(v)
    assert layers[18] == TRUNK - EARLY and ROOTS <= layers[20]
    return layers


@lru_cache(None)
def old_sites():
    # Rebuild the 96 exact reference sets from the twenty halves of 078.
    left, right = json.loads((ROOT / "old.json").read_text())
    assert (len(left), len(right)) == (12, 8)
    sets = set()
    for a, b in product(left, right):
        assert len(a) == len(b) == 126
        k = {(i, 0): 19 - i // 2 for i in range(2, 16, 2)}
        k.update({(16, -2): 11, (14, 2): 11, (16, -4): 10, (14, 4): 10})
        for i, row in enumerate(ROWS[1::2]):
            marks = a[i * 9 : i * 9 + 9] + "0" + b[i * 9 : i * 9 + 9]
            for v, z in zip(row, marks):
                if z in "AB":
                    assert k[v] == int(z, 16)
                elif z != "0":
                    assert v not in k and z in "123456789"
                    k[v] = int(z)
        p = set(k) | {(1, -1)}
        for f in FACES:
            levels = {k[t] for t in near(f) if t in k}
            if levels and (levels == {1} or max(levels) - min(levels) == 1):
                p.add(f)
        layers = bfs(p)
        assert layers[20] == ROOTS and len(layers[37]) == 131
        sets.add(frozenset(layers[37]))
    assert len(sets) == 96
    union = frozenset.union(*sets)
    assert len(union) == 143
    return union


def measure(p):
    layers = bfs(p)
    last = layers[37]
    old = last & old_sites()
    extra = layers[20] - ROOTS
    blocked = old_sites() & set().union(*(near(v) for v in extra))
    assert not blocked & last
    return len(last - old), 131 - len(blocked) - len(old), len(blocked), old


def witnesses():
    seeds = []
    for line in (ROOT / "boards.txt").read_text().splitlines():
        m, e, d, code = line.split()
        p = unpack(code)
        m, e, d = map(int, (m, e, d))
        a, b, c, old = measure(p)
        assert (m, e, d) == (a, b, c)
        seeds.append((m, -d, e, p, old))
    assert len(seeds) == len({z[:3] for z in seeds})
    result = []
    for e in range(132):
        # Keep the best M, then prefer fewer blocked old sites.
        m, neg, start, p, old = max(
            (z for z in seeds if z[2] <= e <= 131 + z[1]), key=lambda z: z[:3]
        )
        q = p - set(sorted(old, reverse=True)[: e - start])
        assert measure(q)[:3] == (m, e, -neg)
        result.append((m, -neg, pack(q)))
    return result


def direction(p):
    layers = bfs(p)
    left = sum(j < 0 for i, j in layers[37] - old_sites())
    when = {v: i for i, row in enumerate(layers) for v in row}
    P = when[16, 2]
    route = (P, when[17, 1], when[18, 0], when[20, 0], when[22, 0])
    assert (left, route) in [(32, (34, 33, 32, 30, 30)), (33, (26, 27, 28, 30, 32))]
    assert any(when.get((19, s)) == (when[18, 0] + when[20, 0]) // 2 for s in (-1, 1))
    return left


def other_route(examples):
    text = (ROOT / "back.txt").read_text()
    p = {v for line, row in zip(text.splitlines(), ROWS) for z, v in zip(line, row) if z == "#"}
    assert diagram(p) == text and measure(p)[:3] == (69, 103, 5)
    result = []
    for e in range(101, 128):
        m, d, code = examples[e]
        assert m == 69 and direction(unpack(code)) == 32
        if e < 103:
            continue
        assert d in (4, 5)
        q = p if d == 5 else p - {(14, -4)}
        mm, start, dd, old = measure(q)
        assert (mm, start, dd) == (69, 108 - d, d) and start <= e
        q = q - set(sorted(old, reverse=True)[: e - start])
        assert measure(q)[:3] == (69, e, d) and direction(q) == 33
        result.append(pack(q))
    return result


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description="Print the board for an exact loss e.")
    parser.add_argument("e", type=int, choices=range(132), metavar="0..131")
    parser.add_argument("--back", action="store_true", help="the 33+36 route at e=103..127")
    args = parser.parse_args()
    e = args.e
    if args.back and not 103 <= e <= 127:
        parser.error("--back needs 103 <= e <= 127")
    w = witnesses()
    code = other_route(w)[e - 103] if args.back else w[e][2]
    print(diagram(unpack(code)), end="")
