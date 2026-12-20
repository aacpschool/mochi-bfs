"""Materialize every node and verify all scores with ordinary four-neighbour BFS."""

from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Enable assertions")


# Independent geometry check adapted from 076 (summit).
def cart(i, j):
    assert not (i + j) % 2
    return (i + j) // 2, (i - j) // 2


def adjacent(p):
    x, y = p
    yield x, y + 1
    yield x + 1, y
    yield x, y - 1
    yield x - 1, y


def audit(W, B, C, P):
    assert min(W, B, C) >= 8 and W % 2 == B % 2 == C % 2 == 0
    assert all(0 < i < W and -B < j < C and (i + j) % 2 == 0 for i, j in P)
    assert {(i, j) for i, j in P if i <= 2 and j <= 2} == {(1, -1), (2, 0)}
    unvisited = {cart(*z) for z in P}
    now = {(0, 0)}
    profile = []
    while now:
        profile.append(len(now))
        now = {u for v in now for u in adjacent(v) if u in unvisited}
        unvisited -= now
    assert not unvisited and len(profile) % 2 == 0
    flags = (
        (1, 3) not in P,
        (3, -1) in P and P.isdisjoint([(3, -3), (3, 1), (4, 2)]),
        (3, 1 - B) not in P,
        (W - 1, 1 - B) not in P,
        (W - 1, C - 1) not in P,
    )
    return W, B, C, len(profile) - 1, profile[-1], flags


def decode(s):
    w, b, c, h = s.split()
    w, b, c = map(int, (w, b, c))
    p = set()
    n = int(h, 16)
    m = 0
    for i in range(w - 1, 0, -1):
        for j in range(c - 1, -b, -1):
            if (i + j) % 2:
                continue
            if n & 1:
                p.add((i, j))
            n >>= 1
            m += 1
    assert n == 0 and 4 * len(h) - m in range(4)
    return audit(w, b, c, p), p


def stem(s, t, l, r):
    # Build in Cartesian coordinates, checking every occupied edge.
    last = max(s + l, t + r)
    marks = {cart(i, 0): i for i in range(0, last + 1, 2)}
    for u, e, sign in [(s, l, -1), (t, r, 1)]:
        marks[cart(u + e + 1, sign)] = u + e + 1
        marks[cart(u - 2 if e == -4 else u, 2 * sign)] = u + e + 2
    for i in range(1, last, 2):
        if cart(i, -1) in marks or cart(i, 1) in marks:
            continue
        a, b = cart(i, -1), cart(i, 1)
        choose = a if all(marks.get(v, i + 1) in (i - 1, i + 1) for v in adjacent(a)) else b
        marks[choose] = i
    for z, d in marks.items():
        near = {marks[v] for v in adjacent(z) if v in marks}
        assert near <= {d - 1, d + 1} and (d == 0 or d - 1 in near)
    out = {(x + y, x - y) for x, y in marks if x or y}
    assert (3, -1) in out and (3, 1) not in out and (4, 2) not in out
    return out


def combine(A, B, l, r, points=None):
    w, b, c, d, f, alpha = A
    x, t, y, z, g, beta = B
    s = b + 2
    assert (s - t in (0, 2) or s - t == -2 and l == r == -2) and t >= 12 and s + c == t + y
    assert s + l + d == t + r + z
    end = max(s + l, t + r)
    for u, k, flags in [(s, l, alpha), (t, r, beta)]:
        assert k in (0, -2, -4) and (k != -4 or flags[1])
        assert end <= u or end == u + 2 and flags[0]
    h = beta[2], alpha[2], alpha[3], alpha[4], beta[4]
    answer = (s + c, w, x, s + l + d, f + g, h)
    if points is None:
        stem(s - t + 12, 12, l, r)
        return answer, None
    board = stem(s, t, l, r)
    for u, sign, child in [(s, -1, points[0]), (t, 1, points[1])]:
        for i, j in child - {(1, -1), (2, 0)}:
            q = (u + j, sign * i)
            assert q not in board
            board.add(q)
    assert audit(s + c, w, x, board) == answer
    return answer, board


def signature(A):
    return (*A[:5], sum(int(v) << i for i, v in enumerate(A[5])))


@lru_cache(None)
def library():
    basic = (ROOT.parents[1] / "crest/library.txt").read_text().splitlines()
    additions = (ROOT / "additions.txt").read_text().splitlines()
    assert len(basic) == 4371 and len(additions) == 2
    shapes = basic + additions
    assert len(set(shapes)) == len(shapes)
    data = [signature(decode(s)[0]) for s in shapes]
    assert data[-2:] == [(20, 12, 18, 23, 68, 4), (20, 16, 16, 21, 72, 8)]
    return shapes, data


def draw(rows, modern=True):
    shapes, data = library()
    index = {s: i for i, s in enumerate(shapes)}
    nodes = []
    parents = []
    for j, line in enumerate(rows):
        if line.endswith(" +"):
            a, b, l, r = map(int, line.split()[:-1])
            assert 0 <= a < j and 0 <= b < j
            left, L, c1 = nodes[a]
            right, R, c2 = nodes[b]
            gap = left[1] + 2 - right[1]
            assert modern or gap in (0, 2)
            stamp, points = combine(left, right, l, r, (L, R))
            info = (
                c1[0] + c2[0],
                c1[1] + c2[1],
                c1[2] + c2[2],
                c1[3] + c2[3] + (gap < 0),
                max(c1[4], c2[4]) + 1,
            )
            parents.append((a, b))
        else:
            number = index[line]
            assert modern or number < 4371
            stamp, points = decode(line)
            assert signature(stamp) == data[number]
            info = (1, int(number == 4371), int(number == 4372), 0, 0)
            parents.append(())
        nodes.append((stamp, points, info))
    used = {len(nodes) - 1}
    for k in range(len(nodes) - 1, -1, -1):
        assert k in used
        used.update(parents[k])
    answer, board, info = nodes[-1]
    return signature(answer), board, info


def rectangle(points):
    sites = {cart(*t) for t in points}
    x0 = min(x for x, y in sites | {(0, 0)})
    x1 = max(x for x, y in sites | {(0, 0)})
    y0 = min(y for x, y in sites | {(0, 0)})
    y1 = max(y for x, y in sites | {(0, 0)})
    return (
        "\n".join(
            "".join(
                "S" if (x, y) == (0, 0) else "#" if (x, y) in sites else "."
                for x in range(x0, x1 + 1)
            )
            for y in range(y0, y1 + 1)
        )
        + "\n"
    )
