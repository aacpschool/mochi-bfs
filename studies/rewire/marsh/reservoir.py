"""Exact 67+31 scores on the two sides of the seam. Keep all possible layers."""

import lzma
import sys
from collections import Counter
from functools import cache
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / s) for s in ("willow", "../frontiers/bloom", "../frontiers/ember")
]
from decode import encode
from model import INDEX, NB, N, initial
from pool import LEFT, RIGHT, candidates, goals, labelrow, middle, old_sites, seam

# A tag gives the two labels at (16,2) in the reduced problems.
# A zero does not require a wall in the physical board.
DIST = {"24": 52, "26": 13, "04": 25, "46": 58, "02": 65, "06": 82}
FREQ = {2: 96742, 4: 13020, 6: 156, 0: 24}


def cuts():
    for row in (HERE / "cuts.txt").read_text().splitlines():
        mode, total, w, l, r, *nums = row.split()
        i, a, j, b = map(int, nums)
        assert int(total) == i + j == 67 and mode in ("XR", "ZR", "YG")
        assert (r[0] != "0") == (mode == "XR")
        k = middle(w) | labelrow(LEFT, l) | labelrow(RIGHT, r)
        extra = goals(
            k,
            [(2 * x - 1, 15 - 2 * s) for s in (LEFT, RIGHT) for x in range(s + 2, 16)],
        )
        assert extra <= old_sites()
        loss = a + b + len(extra) - 31
        assert loss in (0, 1, 2)
        for da in range(loss + 1):
            for db in range(loss + 1 - da):
                for sub in combinations(sorted(extra), loss - da - db):
                    yield (
                        (mode[0], *seam(LEFT, w, l, i, a - da)),
                        (mode[1], *seam(RIGHT, w, r, j, b - db)),
                        extra - set(sub),
                    )


@cache
def halves():
    out = {}
    table = lzma.decompress((HERE / "cover.txt.xz").read_bytes()).decode("ascii")
    for row in table.splitlines():
        fields = row.split()
        if len(fields) > 1:
            name, s, a, b, m, o = fields
            key = name, int(s), a, b, int(m), int(o)
            assert key not in out
            out[key] = {}
            continue
        assert len(row) == 35 and row[0] in "01"
        risk = int(row[0])
        m = int(row[1:], 16)
        assert m < 1 << 135
        z = frozenset(
            (2 * (i // 9) + 1, (15 - 2 * key[1]) * (2 * (i % 9) + 3))
            for i in range(135)
            if m >> i & 1
        )
        assert (
            z not in out[key]
            and len(z - old_sites()) == key[-2]
            and len(z & old_sites()) == key[-1]
        )
        out[key][z] = (risk, None)
    assert len(out) == 142 and sum(map(len, out.values())) == 18402
    assert out.keys() == {k for l, r, _ in cuts() for k in (l, r)}
    return out


@cache
def layers():
    out = {}
    pairs = Counter()
    rows = list(cuts())
    assert len(rows) == 252
    data = {
        k: [(encode(z), risk) for z, (risk, _) in v.items()]
        for k, v in halves().items()
    }
    old = encode(old_sites())
    for l, r, extra in rows:
        t = int(r[2][0])
        e = encode(extra)
        for (a, x), (b, y) in product(data[l], data[r]):
            if x and y:
                continue
            pairs[t] += 1
            v = a | b | e
            assert v.bit_count() == 98 and (v & old).bit_count() == 31
            assert out.setdefault(v, t) == t
    assert pairs == {2: 175794, 4: 34416, 0: 324, 6: 312}
    assert Counter(out.values()) == {2: 91540, 4: 12220, 0: 36, 6: 156}
    for d, z in candidates():
        v = encode(z)
        assert v not in out
        out[v] = (38 - d) // 2
    assert len(out) == 109966
    # Number all candidates before removing the 24 contradictions.
    return [(z, out[z]) for z in sorted(out)]


def shortlist():
    pool = layers()
    out = {}
    for line in (HERE / "pairs.txt").read_text().splitlines():
        tag, h, i, j = line.split()
        h, i, j = int(h), int(i), int(j)
        assert tag in DIST and h <= DIST[tag] and (i, j) not in out
        assert all(
            1 <= v <= len(pool) and pool[v - 1][1] == int(t)
            for v, t in zip((i, j), tag)
        )
        out[i, j] = (tag, h)
    assert Counter(t for t, h in out.values()) == {
        "24": 48,
        "26": 70,
        "04": 12,
        "46": 12,
        "02": 4,
        "06": 6,
    }
    return out


def header(f):
    # Get the unmarked domains from two disjoint one-mark problems of ember.
    d = initial({(29, 1)})
    d[INDEX[29, 1]] = initial({(29, 3)})[INDEX[29, 1]]
    print(N, INDEX[16, 2], file=f)
    for k, m in zip(NB, d):
        print(m, len(k), *k, file=f)


if __name__ == "__main__":
    print(len(layers()), Counter(t for z, t in layers()))
