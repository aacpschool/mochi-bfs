"""Decode all directed edits. Each row includes one common-choice witness."""

import json
from collections import Counter, defaultdict
from functools import cache
from itertools import product

from reservoir import DIST, HERE, encode, layers, old_sites, shortlist

# isort: split
from decode import unpack
from model import CELLS, bfs

PREFIX = "const proof = "
SHAPE = {
    "24": (41, [9, 2, 2, 2, 2], 8),
    "26": (12, [2], 70),
    "04": (24, [8], 12),
    "46": (48, [5, 3, 2, 2, 2, 2], 4),
    "02": (59, [8, 2, 2, 2, 2, 2], 4),
    "06": (73, [8, 3, 2, 2, 2, 2, 2], 2),
}


@cache
def data():
    (line,) = [
        s
        for s in (HERE / "marsh.html").read_text().splitlines()
        if s.startswith(PREFIX)
    ]
    book = json.loads(line[len(PREFIX) : -1])
    assert list(map(tuple, book["cells"])) == CELLS
    assert book["tags"].keys() == DIST.keys()
    return book


def value(cells):
    assert len(cells) == len(set(cells)) and all(0 <= i < len(CELLS) for i in cells)
    return sum(1 << i for i in cells)


def walk():
    book = data()
    masks = []
    prev = 0
    for edit in book["same"]:
        prev ^= value(edit)
        masks.append(prev)
    assert masks == sorted(set(masks)) and len(masks) == 1422
    for tag, (fixed, axes, groups) in book["tags"].items():
        size, shape, n = SHAPE[tag]
        assert size == len(fixed) and list(map(len, axes)) == shape
        patterns = set()
        domains = [set(fixed), *(set().union(*map(set, axis)) for axis in axes)]
        assert sum(map(len, domains)) == len({abs(u) for part in domains for u in part})
        for axis in axes:
            assert not set.intersection(*map(set, axis))
        if tag == "24":
            assert len([v for v in fixed if v > 0]) == 17
            assert all(len(v) == 7 for v in axes[0])
            assert Counter(sum(x > 0 for x in v) for v in axes[0]) == {6: 6, 7: 3}
            assert all(len(v) == 1 and v[0] > 0 for axis in axes[1:] for v in axis)
        if tag[0] == "0":
            assert -1 - CELLS.index((16, 2)) in fixed
        for k, (pick, rows) in enumerate(zip(product(*axes), groups, strict=True), 1):
            change = fixed + [i for part in pick for i in part]
            close = value([i - 1 for i in change if i > 0])
            open_ = value([-i - 1 for i in change if i < 0])
            assert (close | open_).bit_count() == len(change) == DIST[tag]
            assert (close, open_) not in patterns
            patterns.add((close, open_))
            assert len(rows) == len({(i, j) for i, j, r in rows}) == n
            for i, j, r in rows:
                assert 0 <= r < len(masks) and not masks[r] & (close | open_)
                assert shortlist()[i, j][0] == tag
                yield tag, k, i, j, masks[r] | close, masks[r] | open_


@cache
def edits():
    out = {p: [] for p in shortlist()}
    for tag, k, i, j, a, b in walk():
        out[i, j].append((a & ~b, b & ~a))
    assert sum(map(len, out.values())) == 4908
    assert [shortlist()[p][0] for p in out if not out[p]] == ["06", "06"]
    return out


def check():
    def board(z):
        L = bfs(unpack(z))
        r = next((k for k, s in enumerate(L) if (16, 2) in s), 0)
        assert len(L[37] - old_sites()) == 67
        return encode(L[37]), r

    endpoints = [[value(s) for s in row] for row in data()["ends"]]
    for r, row in zip([34, 30], endpoints, strict=True):
        assert len(row) == 2
        for p in row:
            z, d = board(p)
            assert d == r and z.bit_count() == 100
    pool = layers()
    stats = defaultdict(set)
    hist = defaultdict(set)
    clock = defaultdict(set)
    for tag, k, i, j, a, b in walk():
        for h, (idx, p) in enumerate(((i, a), (j, b))):
            z, d = board(p)
            last, t = pool[idx - 1]
            assert z == last and (d == 38 - 2 * t if t else d in (0, 16))
            assert last.bit_count() == 98
            clock[tag, h].add(d)
            if tag == "24":
                cost = min((p ^ v).bit_count() for v in endpoints[h])
                assert cost <= 52
                hist[h].add(cost)
        stats[tag].add((i, j))
    assert {t: len(s) for t, s in stats.items()} == {
        "24": 48,
        "26": 70,
        "04": 12,
        "46": 12,
        "02": 4,
        "06": 4,
    }
    old = encode(old_sites())
    main = stats["24"]
    assert len({i for i, j in main}) == 48
    assert Counter(Counter(j for i, j in main).values()) == {6: 8}
    for i, j in main:
        both = pool[i - 1][0] & pool[j - 1][0]
        assert (both & old).bit_count() == 22 and (both & ~old).bit_count() == 58
    assert Counter(len(edits()[p]) for p in main) == {16: 32, 32: 8, 48: 8}
    print("bridges", {t: len(s) for t, s in stats.items()})
    print("attachments", [(min(a), max(a)) for a in hist.values()])
    print("clocks", dict(clock))
    assert len(edits()) == 152
