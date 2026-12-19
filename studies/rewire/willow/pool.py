"""Upper cover for M=67 and O>=32, from the seam and the two side projections."""

import lzma
import sys
from collections import Counter
from functools import cache
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / s) for s in ("../frontiers/bloom", "../frontiers/ember", "leap")
]
from boards import LEFT, RIGHT, goals, labelrow, middle, old_sites, pack, seam


def cases():
    for row in (HERE / "cuts.txt").read_text().splitlines():
        total, w, l, r, *scores = row.split()
        i, a, j, b = map(int, scores)
        assert int(total) == i + j == 67
        k = middle(w) | labelrow(LEFT, l) | labelrow(RIGHT, r)
        extra = goals(
            k,
            [(2 * x - 1, 15 - 2 * s) for s in (LEFT, RIGHT) for x in range(s + 2, 16)],
        )
        assert extra <= old_sites()
        slack = a + b + len(extra) - 32
        assert slack in (0, 1)
        # Any unused old score can be on the left, right, seam or nowhere.
        for da in range(slack + 1):
            for db in range(slack + 1 - da):
                drops = [None] + (sorted(extra) if slack > da + db else [])
                for omit in drops:
                    yield (
                        seam(LEFT, w, l, i, a - da),
                        seam(RIGHT, w, r, j, b - db),
                        extra - {omit},
                    )


@cache
def halves():
    out = {}
    table = lzma.decompress((HERE / "halves.txt.xz").read_bytes()).decode("ascii")
    for line in table.splitlines():
        row = line.split()
        if len(row) > 1:
            side, labels, flags, m, o = row
            side, m, o = map(int, (side, m, o))
            key = side, labels, flags, m, o
            assert key not in out and side in (LEFT, RIGHT)
            out[key] = {}
            continue
        assert len(line) == 35 and line[0] in "01"
        code = int(line[1:], 16)
        assert code < 1 << 135
        z = frozenset(
            (2 * (v // 9) + 1, (15 - 2 * side) * (3 + 2 * (v % 9)))
            for v in range(135)
            if code >> v & 1
        )
        assert (
            z not in out[key]
            and len(z - old_sites()) == m
            and len(z & old_sites()) == o
        )
        # The second field is unused by the exclusion formula from bloom.
        out[key][z] = (int(line[0]), None)
    assert out.keys() == {k for a, b, c in cases() for k in (a, b)}
    assert len(out) == 50 and sum(map(len, out.values())) == 1975
    return out


@cache
def candidates():
    known = halves()
    found = {}
    pairs = 0
    records = list(cases())
    assert len(records) == 78
    for l, r, middle_old in records:
        t = 38 - 2 * int(r[1][0])
        for (a, (x, _)), (b, (y, _)) in product(known[l].items(), known[r].items()):
            if x and y:
                continue
            layer = a | b | middle_old
            assert len(layer - old_sites()) == 67 and len(layer) in (99, 100)
            assert found.setdefault(layer, t) == t
            pairs += 1
    assert pairs == 10834
    ans = [(found[z], z) for z in sorted(found, key=pack)]
    assert Counter((t, len(z)) for t, z in ans) == {
        (30, 100): 24,
        (30, 99): 776,
        (34, 100): 140,
        (34, 99): 5074,
    }
    return ans


@cache
def category():
    # D denotes an old deletion from an optimum layer. The other 32-board
    # group is disjoint from D, but includes all the nearest 32-bridges.
    drops = Counter(
        (t, z - {v}) for t, z in candidates() if len(z) == 100 for v in z & old_sites()
    )
    assert drops.keys() <= set(candidates())
    assert Counter((t, drops[t, z]) for t, z in candidates() if len(z) == 99) == {
        (30, 1): 760,
        (30, 2): 16,
        (34, 0): 672,
        (34, 1): 4216,
        (34, 2): 154,
        (34, 3): 32,
    }
    return {
        z: (t + 1, "D" if t == 34 and (t, z) in drops else str(len(z) - 67))
        for t, z in candidates()
    }


def gap(a, b):
    return 62 + 2 * (a == "33") + {"33": 3, "D": 1, "32": 0}[b]
