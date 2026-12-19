"""Check all realizations and the metric on physical target sets."""

import sys
from collections import Counter
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "assembly/shift"))
from tiles import bfs, decode

sys.path.pop(0)

# Each switch moves one or two targets, not the intervening paths.
MOVES = {
    281: [
        ([(7, 5)], [(11, 5)]),
        ([(15, 5)], [(17, 3)]),
        ([(17, 5)], [(15, 7)]),
        ([(31, 27), (31, 29)], [(27, 29), (35, 29)]),
        ([(33, 27), (33, 29)], [(29, 27), (29, 29)]),
        ([(39, 17)], [(41, 15)]),
        ([(39, 25)], [(39, 21)]),
        ([(39, 31)], [(37, 29)]),
        ([(41, 31)], [(39, 29)]),
    ],
    272: [
        ([(1, 5)], [(3, 7)]),
        ([(3, 5)], [(1, 3)]),
        ([(27, 27), (35, 27)], [(31, 25), (31, 27)]),
        ([(31, 23)], [(33, 19)]),
        ([(33, 25), (33, 27)], [(29, 25), (29, 27)]),
    ],
}


def times(n, x):
    if n == 281:
        a, b, c, d, e, f, g, h, i = x
        if a > b or b + c > 1 or d + i > 1 or h > e or h > i or i > g or g > f:
            return ()
        return (55,) if b else (53, 55)
    a, b, c, d, e = x
    return (55,) if a + b <= 1 and d <= c + e else ()


def layer(n, row):
    w, b, c, p = decode(row)
    assert (w, b, c) == (42, 30, 32 if n == 281 else 30)
    dist = bfs(w, b, c, p)
    d = max(dist.values())
    z = frozenset(v for v in dist if dist[v] == d)
    assert len(z) == n
    return d, z


@lru_cache(None)
def family(n):
    data = (HERE.parent.parent / "assembly/maple" / "pack.txt").read_text().splitlines()[2:]
    d, base = layer(n, data[3 if n == 281 else 1])
    assert d == (53 if n == 281 else 55)
    moves = MOVES[n]
    old = [p for lose, _ in moves for p in lose]
    new = [p for _, gain in moves for p in gain]
    assert len(old + new) == len(set(old + new))
    assert base.issuperset(old) and base.isdisjoint(new)
    assert all(len(u) == len(v) for u, v in moves)
    core = base.difference(old)
    assert len(core) == (270 if n == 281 else 265)
    assert sum(i == 41 for i, j in core) > 3
    out = {}
    for x in product(range(2), repeat=len(moves)):
        z = core.union(*(pair[i] for pair, i in zip(moves, x)))
        for t in times(n, x):
            out["".join(map(str, x)), t] = z
    assert len(out) == (90 if n == 281 else 21)
    assert core == frozenset.intersection(*out.values())
    return base, core, out


# Four replacements in the bottom left, shared by both frames.
FOUR = {
    (35, -11),
    (37, -13),
    (39, -21),
    (39, -13),
    (35, -19),
    (37, -17),
    (39, -17),
    (39, -9),
}
PATCH = {
    (34, -20),
    (36, -20),
    (36, -16),
    (36, -12),
    (38, -16),
    (38, -10),
    (40, -16),
    (40, -8),
    (36, -18),
    (36, -14),
    (36, -10),
    (37, -21),
    (38, -20),
    (40, -14),
}


@lru_cache(None)
def pieces():
    out = {n: {} for n in MOVES}
    for line in (HERE / "patches.txt").read_text().splitlines():
        count, group, bits, *positions = line.split()
        table = out[int(count)].setdefault(group, {"0" * len(group): set()})
        assert len(bits) == len(group) and bits not in table
        table[bits] = {tuple(map(int, p.split(","))) for p in positions}
    return out


def boards():
    data = (HERE.parent.parent / "assembly/maple" / "pack.txt").read_text().splitlines()[2:]
    for n in MOVES:
        base, core, items = family(n)
        assert len(core & FOUR) == 4 and len(base & FOUR) == 4
        for (x, t), targets in items.items():
            w, b, c, p = decode(data[1 if n == 272 else 3 if t == 53 else 15])
            for group, table in pieces()[n].items():
                p ^= table["".join(x[ord(ch) - 97] for ch in group)]
            for escape in (False, True):
                if escape:
                    p = p ^ PATCH
                z = targets ^ FOUR if escape else targets
                assert len(core - z) == (4 if escape else 0) and len(z) == n
                dist = bfs(w, b, c, p)
                assert max(dist.values()) == t and z == {
                    v for v, d in dist.items() if d == t
                }
                yield n, x, t, escape, z, (w, b, c, p)


def witnesses():
    found = {(n, x, d, e) for n, x, d, e, _, _ in boards()}
    assert len(found) == 222
    print(
        "patches",
        sum(len(table) - 1 for n in MOVES for table in pieces()[n].values()),
        "boards",
        len(found),
    )


def distances(vertices, k):
    adj = {z: [] for z in vertices}
    for a, b in combinations(vertices, 2):
        if len(a - b) <= k:
            adj[a].append(b)
            adj[b].append(a)
    comps = set()
    diam = 0
    for s in vertices:
        q = [s]
        d = {s: 0}
        for z in q:
            assert d[z] == (len(s - z) + k - 1) // k
            for w in adj[z]:
                if w not in d:
                    d[w] = d[z] + 1
                    q.append(w)
        comps.add(frozenset(q))
        diam = max(diam, max(d.values()))
    return sum(map(len, adj.values())) // 2, sorted(map(len, comps)), diam


def report():
    witnesses()
    for n in MOVES:
        base, core, items = family(n)
        V = set(items.values())
        print(
            n,
            "core",
            len(core),
            "layers",
            len(V),
            "times",
            sorted(Counter(d for x, d in items).items()),
        )
        for k in [1, 2, 3]:
            m, parts, diam = distances(V, k)
            print(
                "step", k, "edges", m, "components", *parts, "max finite distance", diam
            )
            if k == 2:
                assert parts == [60 if n == 281 else 21]
                print(
                    "from base",
                    sorted(Counter((len(base - z) + 1) // 2 for z in V).items()),
                )


if __name__ == "__main__":
    report()
