"""Exact distances on a binary assembly, with optional symbolic tiles."""

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O")

HERE = Path(__file__).resolve().parent
ORIGIN = (0, 0)
START = {(1, -1), (2, 0)}


def near(p):
    i, j = p
    return {(i - 1, j - 1), (i - 1, j + 1), (i + 1, j - 1), (i + 1, j + 1)}


def bfs(cells, start):
    assert start in cells
    queue = [start]
    dist = {start: 0}
    for p in queue:
        for v in near(p):
            if v in cells and v not in dist:
                queue.append(v)
                dist[v] = dist[p] + 1
    assert len(dist) == len(cells)
    return dist


def backtrack(dist, p, time):
    assert 0 <= time <= dist[p]
    while dist[p] > time:
        p = min(v for v in near(p) if dist.get(v) == dist[p] - 1)
    return p


def positions(w, b, c):
    return [[(i, j) for j in range(1 - b, c) if (i + j) % 2 == 0] for i in range(1, w)]


def decode(w, b, c, z, bits):
    # For a nonzero z the bitmap stores (i+2,j), including the two entry cells.
    dx = 2 if z else 0
    cells = [(i - dx, j) for row in positions(w + dx, b, c) for i, j in row]
    assert len(bits) == (len(cells) + 3) // 4 and set(bits) <= set("0123456789abcdef")
    mask = int(bits, 16)
    assert mask.bit_length() <= len(cells)
    return {v for k, v in enumerate(reversed(cells)) if mask >> k & 1}


@dataclass
class Arm:
    child: "Node"
    u: int
    sign: int
    code: int
    delay: int = 0

    @property
    def turn(self):
        assert self.code in (0, -2, -4, -6)
        return self.u + (-2 if self.code == -6 else self.code)

    @property
    def port(self):
        return self.u - 2 * (self.code in (-4, -6)), 2 * self.sign

    def place(self, p):
        return self.u + p[1], self.sign * p[0]

    def local(self, p):
        return self.sign * p[1], p[0] - self.u


class Node:
    def __init__(self, num, w, b, c, z):
        self.num, self.w, self.b, self.c, self.z = num, w, b, c, z
        assert z in (-2, 0, 2)
        assert min(w, b, c) >= 12 and not (w % 2 or b % 2 or c % 2)
        self.arms = ()
        self.slots = self.height = 0

    def inside(self, p):
        """Allowed core. Excludes the origin and both entry cells."""
        i, j = p
        return (
            (i + j) % 2 == 0
            and i < self.w
            and -self.b < j < self.c
            and i > (-self.z if j > 2 else 2)
        )

    @classmethod
    def leaf(cls, num, words, hole):
        assert len(words) in (4, 5)
        w, b, c = map(int, words[:3])
        z = int(words[3]) if len(words) == 5 else 0
        v = cls(num, w, b, c, z)
        if words[-1] == "unknown":
            assert hole is not None and (w, b, c, z) == (42, 30, hole[0], 0)
            # Every allowed core cell may be present. The skeleton still owns the port.
            v.slots, v.d, v.base, v.cells = 1, hole[1], 0, 2
            return v
        board = decode(w, b, c, z, words[-1])
        assert START <= board
        assert all(v.inside(p) for p in board - START)
        v.cells = len(board)
        v.dist = bfs(board | {ORIGIN}, ORIGIN)
        v.d = max(v.dist.values())
        assert v.d > 2 and v.dist[2, 0] == 2
        v.goals = sorted(p for p, t in v.dist.items() if t == v.d)
        v.ranks = {p: i for i, p in enumerate(v.goals)}
        v.base = len(v.goals)
        return v

    def branch(self, p):
        # Inverse image can lie in at most one child's core.
        a, b = self.arms
        j = p[1]
        return a if j < a.child.z else b if j > a.child.z else None

    def has(self, p):
        """Membership in the core, with unknowns interpreted as full supports."""
        if not self.inside(p):
            return False
        if not self.arms:
            return bool(self.slots) or p in self.dist
        if p in self.dist or (p[0] < self.lo and p[1] == -(p[0] % 2)):
            return True
        a = self.branch(p)
        return a is not None and a.child.has(a.local(p))

    @classmethod
    def join(cls, num, left, right, l, r, z):
        assert left.z == -right.z
        s, t = left.b + 2, right.b - z
        assert s + left.c == t + right.c
        v = cls(num, s + left.c, left.w, right.w, z)
        assert left.height == right.height
        v.height = left.height + 1
        a, b = v.arms = (Arm(left, s, -1, l), Arm(right, t, 1, r))
        lo = v.lo = min(s, t) - 6
        assert lo >= 4
        ends = {a.turn + 1, b.turn + 1}
        tail = {a.port, b.port, (a.turn + 1, -1), (b.turn + 1, 1)}
        for i in range(lo, max(a.turn, b.turn) + 1, 2):
            tail.add((i, 0))
            k = i - 1
            if k > lo and k not in ends:
                avoid = abs(k - a.port[0]) == 1 and abs(k - a.turn - 2) != 1
                tail.add((k, 1 if avoid else -1))
        assert all(p[0] >= lo and v.inside(p) for p in tail)
        assert {p for p in tail if p[0] == lo} == {(lo, 0)}
        v.dist = bfs(tail, (lo, 0))
        for a in v.arms:
            wanted = {p for p in near((2, 0)) if a.child.has(p)}
            assert wanted
            for q in tail:
                assert not a.child.has(a.local(q))
                hits = {a.local(p) for p in near(q) if a.child.has(a.local(p))}
                assert hits == (wanted if q == a.port else set()), (num, q, hits)
            a.delay = lo + v.dist[a.port] - 2
        d, e = (a.delay + a.child.d for a in v.arms)
        assert d == e and d > lo + max(v.dist.values())
        v.d = d
        v.cells = lo - 1 + len(tail) + left.cells + right.cells - 4
        v.base = left.base + right.base
        v.slots = left.slots + right.slots
        return v

    def point(self, k, time=None):
        """Position at one time on a shortest path to goal k. Both start at 0."""
        if time is None:
            time = self.d
        assert not self.slots and 0 <= k < self.base and 0 <= time <= self.d
        if not self.arms:
            return backtrack(self.dist, self.goals[k], time)
        if time < self.lo:
            return time, -(time % 2)
        a, b = self.arms
        if k >= a.child.base:
            k -= a.child.base
            a = b
        if time <= a.delay + 2:
            return backtrack(self.dist, a.port, time - self.lo)
        return a.place(a.child.point(k, time - a.delay))

    def lookup(self, p):
        """Return (distance, zero-based goal rank) or None off the board."""
        assert not self.slots
        i, j = p
        if p == ORIGIN:
            return 0, None
        if p in START:
            return i, None
        if not self.inside(p):
            return None
        if not self.arms:
            return (self.dist[p], self.ranks.get(p)) if p in self.dist else None
        if p in self.dist:
            return self.lo + self.dist[p], None
        if i < self.lo and j == -(i % 2):
            return i, None
        a = self.branch(p)
        if a is None or not a.child.inside(a.local(p)):
            return None
        found = a.child.lookup(a.local(p))
        if found is None:
            return None
        d, k = found
        if k is not None and a.sign > 0:
            k += self.arms[0].child.base
        return d + a.delay, k


class Pack:
    def __init__(self, text=None, hole=None):
        if text is None:
            text = (HERE / "pack.txt").read_text()
        header, roots, *rows = text.splitlines()
        w, b, n = map(int, header.split())
        ids = list(map(int, roots.split()))
        assert n == len(rows) and len(ids) == 8 and all(0 <= i < n for i in ids)
        self.w, self.b, self.area = w, b, 8 * w * b
        self.nodes = []
        for k, row in enumerate(rows):
            words = row.split()
            if words[-1] == "+":
                i, j, l, r, z = map(int, words[:-1])
                assert 0 <= i < k and 0 <= j < k
                v = Node.join(k, self.nodes[i], self.nodes[j], l, r, z)
            else:
                v = Node.leaf(k, words, hole)
            self.nodes.append(v)
        self.roots = [self.nodes[i] for i in ids]
        for k, v in enumerate(self.roots):
            assert (v.w, v.b, v.c, v.z) == (
                w - 2 * (k & 1),
                b - (k & 2),
                b - 2 * (k >> 2),
                0,
            )
        (self.d,) = {v.d for v in self.roots}
        (self.height,) = {v.height for v in self.roots}
        self.base = sum(v.base for v in self.roots)
        self.slots = sum(v.slots for v in self.roots)
        assert (hole is not None) == bool(self.slots)

    def ratio(self, yield_per_slot=0):
        return Fraction(self.base + self.slots * yield_per_slot, self.area)

    def split(self, k):
        assert not self.slots and 0 <= k < self.base
        for i, v in enumerate(self.roots):
            if k < v.base:
                return i, v, k
            k -= v.base
        raise AssertionError

    def lookup(self, i, p):
        assert 0 <= i < 8
        got = self.roots[i].lookup(p)
        if got is None:
            return None
        d, k = got
        if k is not None:
            k += sum(v.base for v in self.roots[:i])
        return d, k


def slots():
    cases = {}
    for pack in (HERE / "slots.txt").read_text().strip().split("\n\n"):
        header, body = pack.split("\n", 1)
        key = tuple(map(int, header.split()))
        assert key not in cases
        cases[key] = Pack(body, key)
    assert set(cases) == {(c, c + e) for c in (30, 32) for e in (21, 23, 25)}
    return cases
