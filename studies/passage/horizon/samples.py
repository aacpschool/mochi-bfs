"""Check finite steps of the projection and strip accounting on physical boards."""

from collections import Counter, deque
from itertools import pairwise
from random import Random


def wires(depth, pitch, limit):
    slots = 2**depth
    start = (slots - 1) * pitch // 2
    floor = 2 * limit + 4
    open_cells = {(0, i) for i in range(start + 1)} | {(1, start)}

    def visit(y, x, d, size):
        if size == 1:
            open_cells.update((i, x) for i in range(y, floor + 1))
            return
        length = size * pitch // 4
        for sign in [-1, 1]:
            row = y + 2 * (d == -sign)
            if row <= floor - 2:
                if row != y:
                    open_cells.add((y + 1, x))
                open_cells.update((row, x + sign * j) for j in range(length + 1))
                visit(row, x + sign * length, sign, size // 2)

    visit(2, start, 0, slots)
    return open_cells, (0, 0), slots * pitch, 0


def fork(h, w):
    # Two disjoint legs approach the bottom junction from opposite sides.
    # Both junction parents are necessary for their own outside port.
    cells = {(0, w)}
    for sign in (-1, 1):
        cells.update((i, w + sign) for i in range(h + 1))
        cells.update((h, w + sign * i) for i in range(1, w + 1))
    cells.update((h + i, w) for i in range(w - 1))
    return {(h + w - i, j) for i, j in cells}, (h + w, w), 2 * w + 1, 0


def around(p):
    i, j = p
    return ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1))


def reduction(cells, source, gap):
    q = deque([source])
    dist = {source: 0}
    while q:
        v = q.popleft()
        for u in around(v):
            if u in cells and u not in dist:
                dist[u] = dist[v] + 1
                q.append(u)
    d = max(dist.values()) - gap
    if d < 20:
        return None
    layers = [set() for _ in range(d + 1)]
    for p, a in dist.items():
        if a <= d:
            layers[d - a].add(p)
    # Keep an inclusion-minimal set of parents at each successive step.
    for t in range(1, d + 1):
        row = layers[t]
        below = [p for p in layers[t - 1]]
        kids = {v: [p for p in around(v) if p in layers[t - 1]] for v in row}
        degree = Counter(p for v in row for p in kids[v])
        for v in sorted(row):
            if all(degree[p] > 1 for p in kids[v]):
                row.remove(v)
                degree.subtract(kids[v])
        assert all(degree[p] > 0 for p in below)
        assert all(any(degree[p] == 1 for p in kids[v]) for v in row)
    return layers


def check(rows, width, b, k, s):
    d = len(rows) - 1
    early = set().union(*rows[s:])
    parent = {
        v: min(rows[t + 1].intersection(around(v))) for t in range(d) for v in rows[t]
    }
    extra = []
    for t in range(s, d):
        for u in rows[t]:
            for v in rows[t + 1].intersection(around(u)):
                if v != parent[u]:
                    extra.append((u, v))
    assert len(extra) <= 3 * len(rows[s])
    active = {x // b for _, x in rows[0] if x // b < width // b}
    pi = []
    length = 0
    for x in range(width):
        length += x // b in active
        pi.append(length)
    levels = list(range(s, d, k)) + [d]
    raw = travel = 0
    paths = []
    for i, j in pairwise(levels):
        saved = set()
        for v in sorted(rows[i]):
            route = [v]
            for _ in range(j - i):
                route.append(parent[route[-1]])
            u = route[-1]
            travel += j - i
            raw += abs(pi[v[1]] - pi[u[1]])
            if u not in saved:
                saved.add(u)
                paths.append(route)
        assert saved == rows[j]
    assert raw <= travel <= len(early) + k * len(rows[s])
    groups = length // s
    if groups:
        time = travel + groups * (s + b)
        motion = raw + groups * (s + b)
        for price in (2, 5):
            assert (price + 2) ** time >= groups ** (groups * s) * price ** (
                time - motion
            )

    # Each retained segment owns its interior. Drop one offending path
    # for every non-tree contact, then collect complete active strips.
    owner = {}
    for i, path in enumerate(paths):
        for p in path[1:-1]:
            assert p not in owner
            owner[p] = i
    bad = {
        owner[a] for a, z in extra if a in owner and z in owner and owner[a] != owner[z]
    }
    marks = set()
    selected = 0
    for i, path in enumerate(paths):
        segment = path[1:-1]
        if i in bad or len(segment) < 2:
            continue
        if segment[0][1] > segment[-1][1]:
            segment.reverse()
        start, end = segment[0][1], segment[-1][1]
        for band in range((start + b - 1) // b, (end + 1) // b):
            if band not in active:
                continue
            left, right = b * band, b * (band + 1) - 1
            finish = next(j for j, p in enumerate(segment) if p[1] == right)
            begin = max(j for j, p in enumerate(segment[:finish]) if p[1] == left)
            by_column = {p[1]: p for p in segment[begin:finish]}
            for x in range(left, right):
                y, _ = by_column[x]
                pair = (y // 2, x)
                assert pair not in marks
                marks.add(pair)
            selected += 1
    assert len(marks) == (b - 1) * selected
    assert (
        b * selected + k * (len(rows[s]) + len(extra)) + (2 * b + 2) * len(paths) >= raw
    )
    return len(early), len(extra), len(bad), raw, selected, len(marks)


def main():
    if not __debug__:
        raise SystemExit("Enable assertions.")
    rng = Random(106)
    boards = [wires(j, 8, a) for j in range(3, 9) for a in range(j)]
    boards.extend(fork(37, w) for w in range(20, 60))
    for _ in range(400):
        height, width = rng.randrange(10, 40), rng.randrange(20, 80)
        density = rng.uniform(0.51, 0.96)
        cells = {
            (i, j)
            for i in range(height)
            for j in range(width)
            if rng.random() < density
        }
        source = (rng.randrange(height), rng.randrange(width))
        boards.append((cells | {source}, source, width, rng.randrange(9)))
    kept, sums = 0, [0] * 6
    for cells, source, width, gap in boards:
        rows = reduction(cells, source, gap)
        if rows is None:
            continue
        kept += 1
        for b, k, s in [(3, 9, 5), (5, 16, 10), (7, 31, 15)]:
            sums = [a + z for a, z in zip(sums, check(rows, width, b, k, s))]
    print("retained", kept, "checks", 3 * kept)
    assert all(sums)
    print("early extra dropped motion crossings marks", *sums)


if __name__ == "__main__":
    main()
