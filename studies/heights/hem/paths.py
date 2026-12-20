"""Construct the paths and check the finite cases of the proof. No dependencies."""

from collections import deque
from fractions import Fraction

# Twelve rows, excluding the top two. Bit zero is the uppermost remaining row.
LEFT = [879, 289, 879, 728, 695, 685, 699, 642, 699, 685, 695, 728]
RIGHT = [731, 694, 676, 695, 729, 877, 293, 877]
FIRST = [632, 584, 584]
MIDDLE = [584, 584, 975, 513, 513, 639, 576, 591, 585, 585]
LAST = [585, 585, 633, 513, 513]
MOVES = [(0, 1), (0, -1), (1, 0), (-1, 0)]


def cells(cols):
    return {
        (x, y) for x, m in enumerate(cols) for y in range(m.bit_length()) if m >> y & 1
    }


def adj(p):
    x, y = p
    return [(x + dx, y + dy) for dx, dy in MOVES]


def wiring(seq, a, b):
    """Paths among stubs in two padded end columns. Reject internal loops."""
    board = cells([a] + seq + [b])
    ports = {
        p: ("L" if p[0] == 0 else "R") + str(p[1])
        for p in board
        if p[0] in (0, len(seq) + 1)
    }
    for p in board:
        assert sum(q in board for q in adj(p)) == 2 - (p in ports)
    seen = set()
    paths = {}
    for p in sorted(ports):
        if p in seen:
            continue
        seen.add(p)
        t = p
        length = -1
        while nxt := [u for u in adj(t) if u in board and u not in seen]:
            (t,) = nxt
            seen.add(t)
            length += 1
        assert t != p and t in ports
        paths[ports[p] + ports[t]] = length
    assert seen == board
    return paths


def twelve(n, k):
    cols = FIRST + LEFT * n + MIDDLE + RIGHT * k + LAST
    body = cells(cols)
    return assemble(body, len(cols))


def assemble(body, w):
    return {(x, y + 2) for x, y in body} | {(w - 1, 1)} | {(x, 0) for x in range(w)}


def occupied(s, x, y):
    if y >= s - 2:
        x, y = -s - x, s - 1 - y
    if y < 2:
        return ("..###.", ".##.#.")[y][x % 6] == "#"
    return (x + y) % 3 != 1


def cylinder(s):
    """One connected circuit of winding number 1 on the six-column cylinder."""
    inside = {(x, y) for x in range(6) for y in range(s) if occupied(s, x, y)}
    assert len(inside) == 4 * (s - 1)
    previous = None
    p = (2, 0)
    for step in range(len(inside)):
        x, y = p
        inside.remove((x % 6, y))
        near = [(a, b) for a, b in adj(p) if 0 <= b < s and occupied(s, a, b)]
        assert len(near) == 2
        previous, p = p, next(q for q in near if q != previous)
    assert not inside and p[1] == 0 and abs(p[0] - 2) == 6


def crossing(s, n):
    """A subpath touching each end column at only one cell."""
    assert s >= 6 and n >= 2
    parent = {(0, y): None for y in range(s) if occupied(s, 0, y)}
    queue = deque(parent)
    while queue:
        x, _y = p = queue.popleft()
        if x == n - 1:
            path = []
            while p is not None:
                path.append(p)
                p = parent[p]
            return path[::-1]
        for a, b in adj(p):
            if 0 <= a < n and 0 <= b < s and occupied(s, a, b) and (a, b) not in parent:
                parent[a, b] = p
                queue.append((a, b))
    raise ArithmeticError("No crossing")


def straight(out, x1, x2, y1, y2):
    assert x1 == x2 or y1 == y2
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            out.add((x, y))


def stripe(out, s, n, x, y, left, right):
    path = crossing(s, n)
    out.update((x + i, y + j) for i, j in path)
    a = y + path[0][1]
    b = y + path[-1][1]
    straight(out, left, x, a, a)
    straight(out, x + n - 1, right, b, b)
    return a, b


def ripple(out, s, n, x, bottom, row):
    """Replace a two-edge stretch by four edges, once per full gap."""
    inner = row - 1 if bottom else row + 1
    for i in range(1, n - 3):
        if all(not occupied(s, i + j, s - 1 if bottom else 0) for j in range(3)):
            out.remove((x + i + 1, row))
            straight(out, x + i, x + i + 2, inner, inner)


def two(H, n, k):
    """The n-column and k-column stripes end three columns before their bends."""
    h = H - 2
    assert h >= 10
    b = n + 5
    start = b + 6
    w = start + k + 3
    out = set()
    left, right = stripe(out, h - 4, n, 3, 2, 0, b)
    straight(out, 0, 0, 0, left)
    straight(out, b, b, right, h - 1)
    straight(out, 0, b + 3, 0, 0)
    left, right = stripe(out, h - 2, k, start, 0, b + 3, w - 1)
    straight(out, b + 3, b + 3, 0, left)
    straight(out, w - 1, w - 1, 0, right)
    straight(out, 0, w - 1, h - 1, h - 1)
    ripple(out, h - 4, n, 3, False, 0)
    ripple(out, h - 4, n, 3, True, h - 1)
    ripple(out, h - 2, k, start, True, h - 1)
    return assemble(out, w)


def one(H, n):
    w = n + 6
    out = set()
    left, right = stripe(out, H - 2, n, 3, 0, 0, w - 1)
    straight(out, w - 1, w - 1, 0, right)
    return assemble(out, w), left + 2


def bfs(board, H, y=None):
    w = max(x for x, _ in board) + 1
    assert all(0 <= x < w and 0 <= j < H for x, j in board)
    dist = {(0, 0): 0}
    queue = deque(dist)
    edges = 0
    while queue:
        p = queue.popleft()
        for q in adj(p):
            if q in board:
                edges += 1
                if q not in dist:
                    dist[q] = dist[p] + 1
                    queue.append(q)
    assert len(board) == len(dist) == edges // 2 + 1
    m = w - 1
    assert dist[m, 0] == m
    if y is not None:
        assert y >= 2
        return m, dist[0, y] - m
    return m, dist[0, H - 1] - m, dist[m, H - 1] - m


def check12():
    a, b = 584, 585
    assert a == FIRST[-1] & LEFT[0] == LEFT[-1] & MIDDLE[0] == LEFT[-1] & LEFT[0]
    assert b == MIDDLE[-1] & RIGHT[0] == RIGHT[-1] & LAST[0] == RIGHT[-1] & RIGHT[0]
    assert wiring(LEFT, a, a) == {"L3R3": 42, "L6R6": 16, "L9R9": 14}
    assert wiring(RIGHT, b, b) == {"L0R0": 12, "L3R3": 14, "L6R6": 12, "L9R9": 10}
    assert Fraction(5 * 72 + 7 * 38, 5 * 12 + 7 * 8) == Fraction(313, 58)
    for i in range(11):
        for j in range(11):
            assert bfs(twelve(i, j), 12) == (
                17 + 12 * i + 8 * j,
                60 + 72 * i + 38 * j,
                67 + 58 * i + 48 * j,
            )
    print("H=12   121 trees   (m,zL,zR)=(17,60,67)+n*(116,626,626) for (5n,7n)")


def delta(before, after):
    return tuple(b - a for a, b in zip(before, after))


def main():
    check12()
    for s in range(6, 601):
        cylinder(s)
    print("Cylinders s=6..600   one circuit   winding 1")
    count = 0
    for H in [*range(12, 44), 61, 82, 103]:
        h = H - 2
        for n in [2, 3, 4, 7, 12, 18, 31]:
            bfs(two(H, n, n + 1), H)
            count += 1
        n = 6 * ((H + 2) // 3 + 1)
        for r in range(6):
            a, b = n + r, n + (r * 5) % 6
            ref = bfs(two(H, a, b), H)
            g = 4 * (h - 3)
            assert delta(ref, bfs(two(H, a + 6, b), H)) == (6, g + 8, g)
            assert delta(ref, bfs(two(H, a, b + 6), H)) == (6, g, g + 8)
            first, y = one(H, a)
            second, z = one(H, a + 6)
            assert delta(bfs(first, H, y), bfs(second, H, z)) == (6, 4 * (h - 1))
            count += 5
    print(f"{count} additional trees   {H} rows at most   all increments matched")


if __name__ == "__main__":
    main()
