"""Run the boundary certificate and independent checks on the examples."""

import json
import os
import shlex
import subprocess
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from plant import (
    PLANTS,
    TABLE,
    assemble,
    bfs,
    build,
    latest,
    menu,
    neighbors,
    shape,
    zig,
)

HERE = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Enable assertions")


def boundary():
    with TemporaryDirectory() as t:
        exe = Path(t) / "border"
        subprocess.run(
            [
                *shlex.split(os.environ.get("CXX", "c++")),
                "-std=c++17",
                "-O3",
                "-Wall",
                "-Wextra",
                "-pedantic-errors",
                str(HERE / "border.cpp"),
                "-o",
                str(exe),
            ],
            check=True,
        )
        subprocess.run([str(exe)], check=True)


def count(h, w, path):
    # Rebuild the induced edges without using the order of the list.
    ranks = {v: j for j, v in enumerate(path)}
    assert len(ranks) == len(path)
    for v, j in ranks.items():
        assert {ranks[p] for p in neighbors(v) if p in ranks} == {j - 1, j + 1} - {
            -1,
            len(path),
        }
    return len(ranks)


def charge(h, w, path):
    cells = set(path)
    u = 0
    for y in range(8, h - 8):
        for x in range(8, w - 8):
            v = x, y
            if v in cells:
                continue
            for p in neighbors(v):
                if p in cells:
                    continue
                i, j = p
                if not (8 <= i < w - 8 and 8 <= j < h - 8) or p < v:
                    u += 1
    deg = [len(cells.intersection(neighbors(v))) for v in path]
    assert max(deg) <= 3 and min(deg) > 0
    assert 3 * len(cells) - 2 * (h * w - h - w) + u <= 36 + 3 * deg.count(
        1
    ) + 4 * deg.count(3)


def paths():
    tried = 0
    for h in range(10, 46):
        for w in range(10, 46):
            p = zig(h, w)
            z = count(h, w, p)
            assert 3 * z + 64 >= 2 * (h * w - h - w)
            if min(h, w) >= 33:
                assert 0 <= latest(h, w) - z < 35
                charge(h, w, p)
            tried += 1
    print(tried, "base paths checked including every residue pair above the threshold")
    triangle = rect = 0
    # Even a completely filled target region must touch the path only at its corner.
    for h in range(33, 39):
        for w in range(39, 45):
            z = len(zig(h, w))
            for m in range(2, (h - 10) // 3 + 1, 2):
                t = 3 * m
                rows = ["#" * (t - 1 - y) + "." * y for y in range(t - 1)]
                p, tail, k = build(h, w, "t", t - 2, t - 1, rows)
                assert len(p) == z - 3 * m * m - 6 * m + t + 4
                assert k <= 3 * m * m + 6 * m + 36
                interface(p, tail)
                triangle += 1
            for q in [3, 8, w - 13]:
                rows = ["#" * q] * h
                p, tail, k = build(h, w, "r", q + h - 2, 1, rows)
                assert len(p) == len(zig(h, w - q - 3)) + 6
                interface(p, tail)
                rect += 1
    print(
        triangle,
        "full triangles and",
        rect,
        "full rectangles, exactly one contact each",
    )


def interface(p, tail):
    v = set(p)
    assert v.isdisjoint(tail)
    assert [(a, b) for a in p for b in neighbors(a) if b in tail] == [
        (p[-1], next(u for u in tail if tail[u] == 0))
    ]
    assert len(bfs(tail.keys() | v, p[0])) == len(v) + len(tail)


def reduce_board(h, w, dist):
    # Greedily choose an inclusion-minimal supplying set one layer at a time.
    d = max(dist.values())
    levels = [set() for _ in range(d + 1)]
    for p, i in dist.items():
        levels[i].add(p)
    t = len(levels[d])
    k = latest(h, w) - d - 1
    j = k + 3 * t
    for s in [1, -1]:
        a = [x + s * y for x, y in levels[d]]
        assert max(a) - min(a) <= 2 * (k + (49 - TABLE[h % 6][w % 6]) // 3)
    live = set(levels[d])
    chosen = {}
    for i in range(d - 1, -1, -1):
        child = levels[i + 1]
        pred = {v: levels[i].intersection(neighbors(v)) for v in child}
        for p in sorted(levels[i]):
            adj = child.intersection(neighbors(p))
            private = [q for q in adj if len(pred[q]) == 1]
            if private:
                chosen[p] = min(private)
            else:
                levels[i].remove(p)
                for q in adj:
                    pred[q].remove(p)
        assert 1 <= len(levels[i]) <= len(child)
        live.update(levels[i])
    (root,) = levels[0]
    actual = bfs(live, root)
    assert actual == {v: dist[v] for v in live}
    assert len(live) <= d + 1 + j
    assert len(levels[max(0, d - j)]) == 1
    heads = live - set(chosen.values()) - {root}
    assert len(heads) == t - 1
    rem = live - heads
    for v in rem:
        for u in rem.intersection(neighbors(v)):
            assert chosen.get(v) == u or chosen.get(u) == v
    # Examine two far-apart terminals. Maximize the depth of a common ancestor.
    a, b = min(levels[d]), max(levels[d])
    branches = [{a: None}, {b: None}]
    for i in range(d, -1, -1):
        common = levels[i].intersection(*branches)
        if common:
            break
        for branch in branches:
            branch.update(
                {
                    q: p
                    for p in levels[i].intersection(branch)
                    for q in levels[i - 1].intersection(neighbors(p))
                }
            )
    w0 = min(common)
    tree = {w0}
    for branch in branches:
        p = w0
        while branch[p] is not None:
            p = branch[p]
            tree.add(p)
    p = w0
    for level in reversed(levels[:i]):
        p = min(level.intersection(neighbors(p)))
        tree.add(p)
    assert len(tree) == d + 1 + (d - i)
    assert sum(len(tree.intersection(neighbors(v))) for v in tree) == 2 * len(tree) - 2
    charge(h, w, tree)


def examples():
    html = (HERE / "frost.html").read_text()
    data = html.split('<script type="application/json" id="plants">')[1].split(
        "</script>"
    )[0]
    assert json.loads(data) == PLANTS
    cases = 0
    for plant in PLANTS:
        h, w = shape(plant)
        prefix, tail, low = build(h, w, *plant)
        interface(prefix, tail)
        for drop in (0, 100, len(prefix) // 2, len(prefix)):
            dist, l = assemble(h, w, plant, low + drop)
            assert len(prefix) == l + drop
            assert max(dist.values()) == latest(h, w) - 1 - low - drop
            reduce_board(h, w, dist)
            cases += 1
    print(cases, "examples with BFS, disjoint paths and latest common fork checked")
    menu()


if __name__ == "__main__":
    boundary()
    eta = Fraction(22000, 16000000 * 417)
    assert 1 / (4 * (1 + eta)) == Fraction(834000, 3336011) < Fraction(1, 4)
    assert Fraction(30559678, 10**8) < Fraction(3 * 18215557, 2 * 89409760)
    paths()
    examples()
