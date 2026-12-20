"""The twenty edits to node 25 of the shift pack, in diagonal coordinates."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHIFT = HERE.parent / "shift"
sys.path.insert(0, str(SHIFT))

from challenge import inspect_tile, positions
from tiles import bfs, measure

ADD = {
    (33, 5),
    (34, -2),
    (34, 4),
    (34, 8),
    (35, -7),
    (35, 3),
    (37, 5),
    (38, -2),
    (38, 4),
    (40, -2),
    (41, -3),
}
REMOVE = {(34, -6), (34, 0), (34, 6), (35, -5), (35, 5), (36, 0), (38, -8), (38, 0), (40, 0)}


def encode(w, b, c, points):
    bits = "".join(str(int(p in points)) for row in positions(w, b, c) for p in row)
    return f"{w} {b} {c} " + format(int(bits, 2), "x").zfill((len(bits) + 3) // 4)


def boards(alternative=False):
    info, old, _, _ = inspect_tile(25)
    assert info == (42, 30, 32, 53, 280, 42848)
    w, b, c, d, *_ = info
    new = old.union(ADD) - REMOVE
    if alternative:
        new ^= {(38, -2), (36, -2)}
    assert REMOVE <= old and ADD.isdisjoint(old) and len(new ^ old) == 20
    x, y = (bfs(w, b, c, P) for P in (old, new))
    assert max(y.values()) == d
    assert {p: t for p, t in x.items() if t <= 45} == {p: t for p, t in y.items() if t <= 45}
    assert {p for p in x.keys() | y.keys() if (x.get(p) == 46) != (y.get(p) == 46)} == {
        (34, 6),
        (34, 8),
    }
    assert len([p for p in x.keys() & y.keys() if x[p] != y[p]]) == 17
    assert sum(t == d and y.get(p) == d for p, t in x.items()) == 275
    assert measure(encode(w, b, c, new)) == ((w, b, c, d, 0, 0), 281)
    return (w, b, c, d), old, new


def leaf():
    (w, b, c, _), _, new = boards()
    return encode(w, b, c, new)


if __name__ == "__main__":
    (w, b, c, _), _, new = boards()
    for row in positions(w, b, c):
        print("".join("#" if p in new else "." for p in row))
