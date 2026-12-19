"""Scores on a fixed frame, with one optional function of two openings."""

import sys
from collections import defaultdict
from functools import cache
from itertools import combinations, product
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "leap"))
from distance import HERE, Atlas, decode
from marks import CELLS, parse, part

SIDES = ["64a", "64b", "67a", "67b", "68a", "68b", "69a", "69b"]
PAIRS = list(combinations(SIDES, 2))
FIXED = ((9, 5), (11, 5))
BRANCH = ((21, 13), (22, 14))
OTHER = ((22, 18), (24, 18))
UNITS, JOINT, BONUS = map(decode.encode, (FIXED, BRANCH, OTHER))
RULES = {"-": 0, "or": UNITS, "and-": JOINT, "or2": BONUS}
ANCHORS = [
    ("64a", 3, "67a"),
    ("64a", 22, "64b"),
    ("68a", 15, "69a"),
    ("68b", 15, "69b"),
]
TABLES = list(range(1, 13))
FLEX = [1, 2, 3, 5, 6, 9, 13, 14, 15]
TESTS = [
    "64a64b",
    "64a67a",
    "64b67a",
    "67a68b",
    "64b67b",
    "64b68a",
    "67a69b",
    "67b69b",
    "64a69b",
    "67b68a",
    "67b68b",
    "68b69a",
]
NINE = [1, 2, 3, 4, 5, 6, 8, 9, 12]
SIX = [1, 2, 3, 4, 8, 12]


def distances():
    out = {(x, x): 0 for x in SIDES}
    for row in (HERE / "cuts.txt").read_text().splitlines()[1:]:
        a, b, d, _, _ = row.split()
        out[a, b] = out[b, a] = int(d)
    assert len(out) == 64
    return out


D = distances()


def critical(a, b):
    x, y = sorted((a, b))
    return x.startswith("64") and y in ("67b", "68a", "68b", "69a", "69b")


def test(i):
    t = TESTS[i - 1]
    return t[:3], t[3:]


def cycle(a, b, c, d):
    """Maximum possible sum after interchanging the two low endpoints."""
    return D[a, d] + D[c, b]


class Score(NamedTuple):
    code: str
    plus: int
    minus: int

    def joint(self, mask):
        if self.code == "and-":
            return -int(mask & JOINT == JOINT)
        return int(bool(mask & RULES[self.code]))

    def value(self, board):
        return (
            (board & self.plus).bit_count()
            - (board & self.minus).bit_count()
            + self.joint(board)
        )

    def bounds(self, atlas, double_linear=False):
        # Carry the state of just the two exceptional sites. At a union
        # both branches may produce the same state. Keep both extrema.
        special = RULES[self.code]
        assert not self.plus & self.minus and not (self.plus | self.minus) & special
        dp = [{0: (0, 0)}]
        for i in range(len(CELLS)):
            bit = 1 << i
            w = int(bool(self.plus & bit)) - int(bool(self.minus & bit))
            dp.append({bit & special: (w, w)})

        for row in atlas.analysis.book.decoder.nodes:
            a, b = row[:2]
            states = {}
            if len(row) == 3:
                for k, (low, high) in (*dp[a].items(), *dp[b].items()):
                    l, h = states.get(k, (low, high))
                    states[k] = min(l, low), max(h, high)
            else:
                for (i, (x, y)), (j, (l, h)) in product(dp[a].items(), dp[b].items()):
                    assert not i & j and i | j not in states
                    states[i | j] = x + l, y + h
            dp.append(states)
        out = defaultdict(list)
        for v in atlas.vertices:
            r = atlas.analysis.book.groups[v.m][v.k - 1]
            for k, (lo, hi) in dp[r].items():
                if double_linear:
                    assert self.code == "or"
                    out[part(v)].append(
                        (2 * lo + k.bit_count(), 2 * hi + k.bit_count())
                    )
                else:
                    w = self.joint(k)
                    out[part(v)].append((lo + w, hi + w))
        return {
            s: (min(x for x, y in out[s]), max(y for x, y in out[s])) for s in SIDES
        }


def scores():
    rows = []
    for row in (ROOT / "scores.txt").read_text().splitlines():
        number, code, x, y = row.split()
        assert int(number) == len(rows) + 1
        rows.append(Score(code, parse(x), parse(y)))
    assert len(rows) == 15
    return rows


def cover(ranges):
    return [
        (a, b)
        for a, b in product(SIDES, repeat=2)
        if a != b and ranges[a][0] - ranges[b][1] == D[a, b]
    ]


def index(atlas: Atlas):
    @cache
    def identify(p):
        return part(atlas.vertices[atlas.identify(p)])

    return identify
