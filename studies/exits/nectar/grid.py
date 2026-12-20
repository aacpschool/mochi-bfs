"""The two frames and the 111 pairs of instances from ash."""

import importlib.util
import sys
from collections import defaultdict
from functools import cache
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
START = (2, 0)
FIRST = (1, -1)
ORIGIN = (0, 0)
if not __debug__:
    raise RuntimeError("Run without -O")


def pairs():
    path = HERE.parent / "ash" / "verify.py"
    spec = importlib.util.spec_from_file_location("ash_examples", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    groups = defaultdict(dict)
    for _, name, d, escape, z, (_, _, c, cells) in mod.boards():
        groups[c, name, d][int(escape)] = (frozenset(z), cells)
    assert len(groups) == 111
    return groups


def near(q):
    i, j = q
    return {(i + x, j + y) for x, y in product((-1, 1), repeat=2)}


def encode(q):
    i, j = q
    return i * 64 + j + 30


def decode(cell):
    i, j = divmod(cell, 64)
    return i, j - 30


def ports(c):
    return {(18, -14), (28, -14), (28, 14), (14, c - 16)}


class Frame:
    def __init__(self, c):
        self.c = c
        self.rows = [
            [(i, j) for j in range(-29, c) if (i - j) % 2 == 0] for i in range(1, 42)
        ]
        self.cells = [
            (i, j)
            for row in self.rows
            for i, j in row
            if i > 2 or j > 2 or (i, j) in (FIRST, START)
        ]
        self.index = {q: i for i, q in enumerate(self.cells)}
        self.nb = [
            tuple(sorted(self.index[p] for p in near(q) if p in self.index))
            for q in self.cells
        ]
        self.angles = {q for q in self.cells if q[0] % 2 == 0}
        self.faces = set(self.cells) - self.angles - {FIRST}
        self.touch = {f: near(f) & self.angles for f in self.faces}
        self.around = {v: near(v) & self.faces for v in self.angles}
        # From either end of a step, there are one or two possible bridges.
        # The masks list the other corners that would spoil each bridge.
        self.steps = [[] for p in self.cells]
        for p in self.angles:
            links = defaultdict(list)
            for f in sorted(self.around[p]):
                for v in sorted(self.touch[f] - {p}):
                    links[v].append(
                        tuple(self.index[q] for q in self.touch[f] - {p, v})
                    )
            for v, by in links.items():
                assert 1 <= len(by) <= 2
                x, y = by[0], by[-1]
                j = self.index[v]
                self.steps[self.index[p]].append(
                    (j, 1 << j, x, y, sum(1 << u for u in x), sum(1 << u for u in y))
                )

    def walk(self, cells):
        assert cells <= self.index.keys() and {FIRST, START} <= cells
        dist = {ORIGIN: 0}
        queue = [ORIGIN]
        for v in queue:
            for p in near(v) & cells - dist.keys():
                dist[p] = dist[v] + 1
                queue.append(p)
        assert len(dist) == 1 + len(cells)
        return dist

    def draw(self, cells):
        return "\n".join(
            "".join("#" if q in cells else "." for q in row) for row in self.rows
        )

    def parse(self, data):
        lines = data.splitlines()
        if list(map(len, lines)) != list(map(len, self.rows)) or set("".join(lines)) - {
            "#",
            ".",
        }:
            raise ValueError("Expected the 41 rows of a board")
        return {
            q
            for row, line in zip(self.rows, lines)
            for q, s in zip(row, line)
            if s == "#"
        }


@cache
def frame(c):
    assert c in (30, 32)
    return Frame(c)
