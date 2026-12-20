"""Rebuild fixed-frame boards from two strips and a six-digit middle line."""

import sys
from collections import defaultdict
from functools import cache
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
MIST = HERE.parent / "mist"
sys.path.insert(0, str(HERE.parent))
from frame38 import FACES, bfs, diagram, near, old_sites, pack

CAPS = {64: 42, 67: 33, 68: 31, 69: 25}
# A side is indexed by the fixed 9 at (r,3) in half coordinates.
LEFT = 8
RIGHT = 7


def coord(r, x, y):
    return 2 * x, (15 - 2 * r) * 2 * y


def labelrow(r, text):
    return {coord(r, x, 1): int(t) for x, t in enumerate(text, r + 1) if t != "0"}


def middle(word):
    return {(2 * x, 0): int(t) for x, t in enumerate(word, 9) if t != "0"}


def goals(k, faces):
    return frozenset(f for f in faces if {k[v] for v in near(f) if v in k} == {1})


def seam(r, word, text, m, o):
    """Roles at the last row which still have to be supplied by the side."""
    assert len(text) == 14 - r
    k = labelrow(r, text) | middle(word)
    need = []
    for x, c in enumerate(text, r + 1):
        v = coord(r, x, 1)
        if c == "0":
            need.append("0")
            continue
        n = k[v]
        flags = 3
        for i in (x, x + 1):
            if i < r + 2:
                continue
            f = 2 * i - 1, 15 - 2 * r
            values = [k[p] for p in near(f) if p in k]
            t = max(values)
            if t > 1 and t - min(values) != 1:
                continue
            if t == n + 1:
                flags &= ~1
            if t == n and values.count(t) == 1:
                flags &= ~2
        need.append(str(flags))
    return r, text, "".join(need), int(m), int(o)


def cases():
    out = []
    for line in (HERE / "cuts.txt").read_text().splitlines():
        total, w, l, r, i, a, j, b = line.split()
        left = seam(LEFT, w, l, i, a)
        right = seam(RIGHT, w, r, j, b)
        k = middle(w) | labelrow(LEFT, l) | labelrow(RIGHT, r)
        extra = goals(
            k,
            [(2 * x - 1, 15 - 2 * s) for s in (LEFT, RIGHT) for x in range(s + 2, 16)],
        )
        assert extra <= old_sites()
        assert len(w) == 6 and int(i) + int(j) == int(total)
        assert int(a) + int(b) + len(extra) == CAPS[int(total)]
        out.append((int(total), w, left, right, extra))
    return out


def risk(r, k):
    return (4, -2) in k if r == LEFT else (4, 2) in k or (6, 2) in k


def unpack_tile(r, code):
    assert len(code) == 14 * 9 and code.isdecimal()
    return {
        coord(r, i // 9 + 1, i % 9 + 1): int(t) for i, t in enumerate(code) if t != "0"
    }


def pack_tile(r, k):
    return "".join(
        str(k.get(coord(r, x, y), 0)) for x in range(1, 15) for y in range(1, 10)
    )


@cache
def tiles():
    lookup = defaultdict(dict)
    for line in (HERE / "tiles.txt").read_text().splitlines():
        r, text, flags, m, o, code = line.split()
        r = int(r)
        key = (r, text, flags, int(m), int(o))
        k = unpack_tile(r, code)
        assert pack_tile(r, k) == code
        assert {
            v: t for v, t in k.items() if abs(v[1]) == 2 and v[0] > 2 * r
        } == labelrow(r, text)
        assert k[coord(r, r, 3)] == 9
        target = goals(k, [f for f in FACES if f[1] * (15 - 2 * r) > 1])
        assert len(target & old_sites()) == int(o) and len(target - old_sites()) == int(
            m
        )
        assert target not in lookup[key]
        lookup[key][target] = (risk(r, k), k)
    assert set(lookup) == {side for _, _, l, r, _ in cases() for side in (l, r)}
    return dict(lookup)


def fill(l, r, w):
    k = {(i, 0): 19 - i // 2 for i in range(2, 16, 2)}
    k.update(
        {
            (12, 0): 12,
            (10, -2): 14,
            (12, -2): 13,
            (16, -2): 11,
            (14, 2): 11,
            (16, -4): 10,
            (14, 4): 10,
        }
    )
    assert k.keys().isdisjoint(l) and k.keys().isdisjoint(r)
    k.update(l | r | middle(w))
    p = set(k) | {(1, -1)}
    for f in FACES:
        t = {k[v] for v in near(f) if v in k}
        if t and (t == {1} or max(t) - min(t) == 1):
            p.add(f)
    return p


def all_boards():
    data = tiles()
    for i, (m, w, left, right, extra) in enumerate(cases(), 1):
        for (a, (p, l)), (b, (q, r)) in product(
            data[left].items(), data[right].items()
        ):
            if p and q:
                continue
            last = a | b | extra
            board = fill(l, r, w)
            assert len(last & old_sites()) == CAPS[m] and len(last - old_sites()) == m
            route = bfs(board)
            assert route[37] == last
            assert all(v in route[38 - 2 * t] for v, t in (l | r | middle(w)).items())
            yield m, i, w, board, last


def groups():
    result = defaultdict(dict)
    for m, i, w, board, last in all_boards():
        key = pack(last)
        if key not in result[m]:
            result[m][key] = [board, []]
        result[m][key][1].append(i)
    return {m: [v[k] for k in sorted(v)] for m, v in result.items()}


def paired(board, x=24):
    """Two boards 15 cells apart. Input: representative at M=69 from groups()."""
    assert x in (22, 24)
    b = board | {(13, 15), (15, 19), (24, 16)}
    off = {(15, 15), (18, 16), (18, 18), (21, 15), (24, 14)}
    on = {
        (13, 17),
        (20, 16),
        (20, 18),
        (21, 19),
        (22, 14),
        (23, 19),
        (x, 18),
        (25, 19),
        (26, 18),
        (27, 19),
    }
    assert off <= b and not on & b
    return b - off | on, b


def gallery():
    data = groups()
    for left, right in zip(data[68], data[69], strict=True):
        a, b = paired(right[0])
        assert bfs(a)[37] == bfs(left[0])[37] and bfs(b)[37] == bfs(right[0])[37]
        left[0], right[0] = a, b
    return data


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("new", type=int, choices=sorted(CAPS))
    parser.add_argument("number", nargs="?", type=int, default=1)
    args = parser.parse_args()
    entries = gallery()[args.new]
    if not 1 <= args.number <= len(entries):
        parser.error(f"number must be in 1..{len(entries)}")
    print(diagram(entries[args.number - 1][0]), end="")
