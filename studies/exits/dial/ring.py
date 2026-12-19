"""Recover the early region, then enumerate its possible distance layers."""

import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ports"))
from problem import board, early, near, ports

if not __debug__:
    raise RuntimeError("Run without -O")

START = (2, 0)
FIRST = (1, -1)


def rows(c):
    out = {}
    for line in (HERE / "ring.txt").read_text().splitlines():
        frame, tag, *rest = line.split()
        if int(frame) == c:
            pts = [tuple(map(int, key.split(","))) for key in rest]
            assert pts == sorted(set(pts)) and tag not in out
            out[tag] = set(pts)
    return out["marks"], out["corners"]


def component(seed, allowed, edges):
    seen = set(seed)
    queue = list(seed)
    for p in queue:
        for v in edges[p] & allowed - seen:
            seen.add(v)
            queue.append(v)
    return seen


class Ring:
    def __init__(self, c):
        self.c = c
        self.P = ports(c, 15)
        self.E = early(c)
        self.T, self.witness = rows(c)
        self.all = board(c) | {START}
        self.angles = {q for q in self.all if not q[0] % 2}
        self.faces = self.all - self.angles
        self.edges = {
            p: {
                q for f in near(p) & self.faces for q in near(f) & self.angles if p != q
            }
            for p in self.angles
        }
        assert self.T <= self.faces
        excluded = set().union(*(near(q) for q in self.T))
        assert not (self.P | {START}) & excluded
        self.B = component({START}, self.angles - self.P - excluded, self.edges)
        self.N = set().union(*(self.edges[p] for p in self.B)) - self.B - self.P
        assert (len(self.B), len(self.N)) == ((32, 63) if c == 30 else (34, 65))
        assert self.N <= excluded and self.witness <= self.N
        assert len(self.T) == len(self.witness) == c
        # A marker touching a kept angle would no longer protect the same region.
        for f in self.faces:
            if not near(f) & (self.B | self.P):
                assert len(near(f) & self.witness) <= 1
        self.region = self.B | self.P
        self.optional = {
            p
            for p in self.B - {START}
            if self.P <= component({START}, self.region - {p}, self.edges)
        }
        self.bridge = {
            f: near(f) & self.region for p in self.B for f in self.faces & near(p)
        }
        assert len(self.optional) == (3 if c == 30 else 7)
        self.connected = 0

    def schedules(self):
        # An angle reached before the ports is either selected now or absent
        # from this part of the walk. It may still be present at a later time.
        choices = sorted(self.optional)
        forced = self.region - self.optional
        self.connected = 0
        for bits in product((False, True), repeat=len(choices)):
            active = forced | {q for q, bit in zip(choices, bits) if bit}
            if component({START}, active, self.edges) != active:
                continue
            self.connected += 1
            links = {
                frozenset(a & active)
                for a in self.bridge.values()
                if len(a & active) > 1
            }
            yield from self.extend(links, {START: 2}, {START}, active - {START})

    def extend(self, links, D, front, unused):
        if not unused:
            assert front == self.P
            yield D
            return
        allowed = front | unused
        if component(front, allowed, self.edges) != allowed:
            return
        # A face opened next to the current layer must avoid all earlier layers.
        seen = {
            link - front
            for link in links
            if link <= allowed and link & front and link & unused
        }
        if unused == self.P:
            candidates = [self.P]
        else:
            free = sorted(set().union(*seen) - self.P)
            candidates = (
                {v for v, ok in zip(free, bits) if ok}
                for bits in product((False, True), repeat=len(free))
            )
        for layer in candidates:
            if not layer:
                continue
            # All selected faces may be opened together. Their active corners
            # have exactly the current time and/or the next time.
            if set().union(*(t for t in seen if t <= layer)) != layer:
                continue
            r = max(D.values()) + 2
            yield from self.extend(
                links, D | dict.fromkeys(layer, r), layer, unused - layer
            )

    def check_routes(self, D):
        t = max(D.values())
        assert {q for q, r in D.items() if r == t} == self.P
        used = D.keys() - self.P
        assert used <= self.B and len(self.B - used) <= 3
        # Any non-port route would need fresh angles at t,t+2,...,t+14.
        assert len(self.B - used) < 8
        missing = self.E - used
        if not missing:
            return
        assert self.c == 32 and missing == {(20, 4)}
        # Bound a late route by walks. Angles adjacent to a marked goal
        # are forbidden until d-1. A goal cannot serve as an earlier face.
        safe = {f for f in self.faces if not near(f) & used}
        layer = self.P
        touched = set()
        for j in range(1, 18):
            if j % 2:
                layer = set().union(*(near(q) for q in layer)) & safe
                if j < 17:
                    layer -= self.T
                touched |= layer
            else:
                layer = (
                    set().union(*(near(q) for q in layer)) & self.angles - self.P - used
                )
                if j < 16:
                    layer = {v for v in layer if not near(v) & self.T}
        assert not (near((20, 4)) & touched)
