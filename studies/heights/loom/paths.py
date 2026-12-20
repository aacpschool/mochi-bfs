"""Periodic witnesses for the sharp two-exit delays in heights 5 through 11."""

from collections import deque
from fractions import Fraction
from math import log1p

from bounds import TABLE

# Left and right periods, their multiplicities, and their adapters.
PARTS = {
    3: ([7, 4, 7, 1], [5], 1, 8, [], []),
    4: ([15, 8, 15, 1], [9, 11, 10, 11], 2, 5, [], []),
    5: ([21], [17, 23, 20, 23], 4, 1, [], []),
    6: ([43, 42, 43, 45, 37, 45], [33, 47, 40, 47], 2, 3, [], []),
    7: (
        [83, 90, 107, 45, 101, 93],
        [93, 87, 88, 111, 33, 111, 88, 87, 93, 65],
        3,
        2,
        [],
        [],
    ),
    8: (
        [189, 163, 186, 203, 89, 215, 180, 167, 185, 139, 186, 163, 189, 133],
        [187, 173, 183, 144, 183, 173, 187, 130],
        1,
        2,
        [131, 130],
        [130, 131],
    ),
    9: (
        [269, 379, 322, 379, 269, 373, 349, 355, 442, 139, 441, 353, 349, 373],
        [347, 338, 347, 365, 437, 149, 437, 365],
        5,
        8,
        [383, 320, 335, 329],
        [329, 377, 257],
    ),
}


def rows(mask):
    return [i for i in range(mask.bit_length()) if mask >> i & 1]


def cells(pattern):
    return {(x, y) for x, m in enumerate(pattern) for y in rows(m)}


def neighbors(p, points):
    x, y = p
    return {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)} & points


def wiring(seq, left, right):
    """Return the pairing of external stubs and the number of internal cells."""
    points = cells([left, *seq, right])
    ends = {
        p: ("R" if p[0] else "L") + str(p[1])
        for p in points
        if p[0] in (0, len(seq) + 1)
    }
    for p in points:
        assert len(neighbors(p, points)) == (1 if p in ends else 2)
    seen = set()
    lengths = {}
    for p in sorted(ends):
        if p in seen:
            continue
        seen.add(p)
        q = p
        count = -1
        while options := neighbors(q, points) - seen:
            (q,) = options
            seen.add(q)
            count += 1
        assert q in ends and p != q
        lengths[ends[p], ends[q]] = count
    assert seen == points
    return lengths


def through(pattern):
    """Each port passes straight through. Check all cells including the seam."""
    ports = pattern[0] & pattern[-1]
    lengths = wiring(pattern, ports, ports)
    assert len(lengths) == ports.bit_count()
    return [lengths[f"L{i}", f"R{i}"] for i in rows(ports)]


def increments(h):
    left, right, nl, nr, pre, post = PARTS[h]
    l, r = through(left), through(right)
    assert len(l) == (1 if h <= 4 else 3)
    pl, pr = left[0] & left[-1], right[0] & right[-1]
    last = 1 << (h - 1)
    assert pl == 1 if h <= 4 else (pl & (1 | last)) == 1 | last
    outer = 1 | last
    if pre:
        assert pre[0] & outer == post[-1] & outer == outer
        assert pre[-1] & right[0] == post[0] & right[-1] == pr
        a = wiring(pre, outer, pr)
        b = wiring(post, pr, outer)
        if h == 8:
            assert a == {("L0", "R1"): 3, ("L7", "R7"): 2}
            assert b == {("L1", "R0"): 3, ("L7", "R7"): 2}
        else:
            assert h == 9
            assert a == {("L0", "R6"): 10, ("L8", "R8"): 4, ("R0", "R3"): 6}
            assert b == {("L0", "R0"): 3, ("L3", "L6"): 6, ("L8", "R8"): 3}
    else:
        assert pr == outer
    width = len(left) * nl + len(right) * nr
    assert l[-1] * nl == r[-1] * nr
    delay = sum(l) * nl + sum(r[:-1]) * nr
    assert Fraction(delay, width) == Fraction(*TABLE[h][2:])
    return l, r, width, delay


def module(h, n):
    """Row zero is the main road. Row one is open only at the right end."""
    left, right, nl, nr, pre, post = PARTS[h]
    pl = left[0] & left[-1]
    last = 1 << (h - 1)
    outer = 1 | last
    if h <= 4:
        cap = 1
        fork = (1 << h) - 1
        end = 2
    else:
        _, middle, _ = rows(pl)
        cap = ((1 << (middle + 1)) - 1) | last
        fork = 1 | ((1 << h) - (1 << middle))
        end = h + 1
    field = (
        [cap]
        + [pl] * 2
        + left * (n * nl)
        + [pl] * 2
        + [fork]
        + [outer] * 2
        + pre
        + right * (n * nr)
        + post
        + [outer] * 2
    )
    masks = [(m << 2) | 1 for m in field]
    masks[-1] |= 2
    return masks, (0, end), (len(masks) - 1, h + 1)


def bfs(h, n):
    masks, u, v = module(h, n)
    pts = cells(masks)
    s = (0, 0)
    q = deque([s])
    dist = {s: 0}
    edges = 0
    while q:
        p = q.popleft()
        adj = neighbors(p, pts)
        edges += len(adj)
        for b in adj:
            if b not in dist:
                dist[b] = dist[p] + 1
                q.append(b)
    assert len(pts) == len(dist) == edges // 2 + 1
    m = dist[len(masks) - 1, 0]
    assert m == len(masks) - 1 and max(y for x, y in pts) == h + 1
    assert u[1] >= 2 and v[1] >= 2
    return m, dist[u] - m, dist[v] - m


def main():
    coeff = {1: 1.0, 2: 2.0, 3: 1 / log1p(1), 4: 2 / log1p(2 / 3)}
    print("H lanes_L lanes_R slope_m slope_z intercepts(m,L,R) C_H")
    for h in PARTS:
        l, r, w, z = increments(h)
        H = h + 2
        coeff[H] = 2 * coeff[h] / (((H - 1) // 2) * log1p(w / z))
        m, x, y = bfs(h, 0)
        for n in range(1, 25):
            assert bfs(h, n) == (m + n * w, x + n * z, y + n * z)
        print(H, l, r, w, z, (m, x, y), f"{coeff[H]:.9f}")
    print(f"Checked {25 * len(PARTS)} full modules by BFS.")


if __name__ == "__main__":
    main()
