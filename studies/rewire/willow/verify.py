"""Check the walks and dual certificates. --full rebuilds all board families."""

from argparse import ArgumentParser
from collections import defaultdict
from itertools import pairwise, product

from cross import changes, summary
from families67 import compile_all
from pool import HERE, candidates, category, gap, old_sites
from scores import check_dual, ranges
from viewer import verify
from walk67 import Atlas, decode, frame, routes, status, walk


def check_paths():
    layers = candidates()
    code = category()
    assert len(layers) == len(code) == 6014
    edits = defaultdict(dict)
    pairs = defaultdict(set)
    for row in (HERE / "report.txt").read_text().splitlines():
        kind, *items = row.split()
        if kind == "gap":
            a, b, d, n = items
            assert int(d) == gap(a, b)
        elif kind == "edit":
            h, w, x, y = items
            p, q = map(frame.unpack, (x, y))
            assert len(p ^ q) == int(d) and not p & q and int(w) > 0
            edits[a, b][int(h)] = (p, q)
        elif kind == "layers":
            i, j, n = map(int, items)
            x, y = layers[i - 1][1], layers[j - 1][1]
            assert n > 0 and code[x] == (31, a) and code[y] == (35, b)
            pairs[a, b].add((x, y))
        else:
            assert kind == "group"
    assert edits.keys() == set(product(("33", "32"), ("33", "D", "32")))
    moves = defaultdict(list)
    seen = set()
    for a, b, h, path in routes():
        assert 1 <= h <= 8 and (a, b, h) not in seen
        seen.add((a, b, h))
        lv = [frame.bfs(p) for p in path]
        z = [frozenset(t[37]) for t in lv]
        assert [code[s] for s in z] == [(31, "33"), (31, a), (35, b), (35, "33")]
        assert (z[1], z[2]) in pairs[a, b]
        assert all((16, 2) in v[t] for v, t in zip(lv, [30, 30, 34, 34], strict=True))
        assert all(len(u - old_sites()) == 67 for u in z)
        assert [len(x ^ y) for x, y in pairwise(path)] == [
            2 * (a == "32"),
            gap(a, b),
            {"33": 0, "D": 2, "32": 12}[b],
        ]
        x, y = path[1:3]
        move = (x - y, y - x)
        assert move == edits[a, b][h]
        moves[a, b].append(move)
    assert len(seen) == 48
    for (a, b), data in edits.items():
        seq = [(decode.encode(x), decode.encode(y)) for x, y in data.values()]
        assert seq == changes(b, dict.fromkeys(seq))
    for a in ("33", "32"):
        for b in ("33", "D", "32"):
            target = set()
            for x, y in pairs[a, b]:
                if a == "32":
                    assert (29, 5) not in x
                    x = x | {(29, 5)}
                if b == "32":
                    assert {(23, 9), (25, 17)} <= y and not {
                        (21, 7),
                        (21, 9),
                        (27, 19),
                    } & y
                    y = (y - {(23, 9), (25, 17)}) | {(21, 7), (21, 9), (27, 19)}
                if b == "D":
                    (p,) = [v for v in [(23, 19), (27, 19)] if v not in y]
                    y = y | {p}
                target.add((x, y))
            assert target == pairs["33", "33"]
    print("last layers", len(layers), "paths", len(seen))
    check_dual(moves)


def check_walks():
    atlas = Atlas()
    path = next(q for a, b, n, q in routes() if (a, b, n) == ("33", "33", 1))
    x, y = (decode.encode(path[j]) for j in (0, 3))
    book = atlas.analysis.book
    u, v = (decode.encode(book.select(67, k)[1]) for k in (13, 49))
    if status(u)[0] != 31:
        u, v = v, u
    for a, b in ((u, v), (y, x), (u, x), (x, x)):
        for allow, drop, d in [
            (0, False, 67),
            (1, True, 65),
            (1, False, 64),
            (2, True, 63),
            (2, False, 62),
        ]:
            seq = walk(atlas, a, b, allow, drop)
            assert seq[0] == a and seq[-1] == b
            cost = max(((p ^ q).bit_count() for p, q in pairwise(seq)), default=0)
            if status(a) == status(b):
                assert cost <= 16
            else:
                assert cost == d
            visited = [status(p) for p in seq]
            assert sum(k != "33" for t, k in visited) <= allow
            if drop:
                assert (35, "32") not in visited
    print("walks ok")


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--full", action="store_true")
    p.add_argument("--walks", action="store_true")
    args = p.parse_args()
    check_paths()
    verify()
    if args.walks:
        check_walks()
    if args.full:
        nodes, roots = compile_all()
        ranges(nodes, roots)
        log, _ = summary(nodes, roots)
        assert log == (HERE / "report.txt").read_text()
        print("all pairs checked")


if __name__ == "__main__":
    main()
