"""BFS, virtual targets and the two local obstructions, without a coefficient table."""

from collections import deque
from itertools import product
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
# Files use # for walkable cells. Both the real board and the rotated lattice start at 0.
SPECS = [
    ("seven", (12, 7), 21, (8, 3), (14, 13, 78, 20, 22, 7, 8)),
    ("eight", (0, 0), 17, (8, 4), (11, 11, 55, 14, 16, 8, 8)),
    ("road", (4, 0), 21, (6, 8), (17, 13, 84, 23, 24, 5, 6)),
]


def neighbors(x, y):
    return [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]


def incident(x, y, sign=1):
    return {(x + sign * i, y + sign * j) for i, j in product(range(2), repeat=2)}


def walk(board, start):
    cells = {(i, j) for i, row in enumerate(board) for j, x in enumerate(row) if x == "#"}
    q = deque([start])
    d = {start: 0}
    while q:
        p = q.popleft()
        for z in neighbors(*p):
            if z in cells and z not in d:
                d[z] = d[p] + 1
                q.append(z)
    assert set(d) == cells
    return d


def virtual(centers):
    feeds = set()
    for x, k in centers.items():
        if k == 1:
            for f in incident(*x, -1):
                if max(centers.get(z, 0) for z in incident(*f)) == 1:
                    feeds.update(incident(*f))
    return {f for z in feeds for f in incident(*z, -1) if incident(*f).isdisjoint(centers)}


def audit(spec):
    name, source, D, base, expected = spec
    board = (ROOT / f"{name}.txt").read_text().splitlines()
    n, m = len(board), len(board[0])
    assert all(len(r) == m and set(r) <= {"#", "."} for r in board)
    d = walk(board, source)
    assert max(d.values()) == D
    # Keep only centers lying on a shortest path to some true terminal.
    traces = {p for p, t in d.items() if t == D}
    for t in range(D - 1, -1, -1):
        traces.update(
            p for p, k in d.items() if k == t and any(q in traces for q in neighbors(*p))
        )

    def point(x, y, white=0):
        return base[0] + x + y + white, base[1] + x - y

    def label(p):
        return D - d[p] if p in d else -1

    centers = {}
    goals = set()
    for r, c in traces:
        t = label((r, c))
        x, y = r - base[0], c - base[1]
        if t >= 3 and t % 2:
            z = ((x + y) // 2, (x - y) // 2)
            assert point(*z) == (r, c)
            centers[z] = (t - 1) // 2
        if t == 0:
            z = ((x + y - 1) // 2, (x - y - 1) // 2)
            assert point(*z, 1) == (r, c)
            goals.add(z)
    more = virtual(centers)
    assert goals <= more
    # Confirm that the local pictures in the C++ symmetry test come
    # from the three shortest-path unions, in the same coordinates.
    top, left = {"seven": (-3, -4), "eight": (-2, -4), "road": (0, 0)}[name]
    digits = "".join(
        str(centers.get((top + x, left + y), 0)) for x, y in product(range(6), repeat=2)
    )
    assert f'"{digits}"' in (ROOT / "symmetry.cpp").read_text()
    if name == "road":
        area = set(product(range(3), (1, 2)))
        forced = (1, 3)
        missed = (1, 2)
        assert centers[(2, 4)] == centers[(3, 4)] == 2 and centers[(2, 5)] == 3
        assert more - goals == {missed}
        # Every retained 1 has a target beyond the reach of any other 1.
        # Each subsequent parent is forced even if all blockers are removed.
        for x, k in centers.items():
            if k == 1:
                assert any(
                    all(
                        max(abs(z[0] - y[0]), abs(z[1] - y[1])) > 1
                        for y in incident(*f)
                        for z, v in centers.items()
                        if v == 1 and z != x
                    )
                    for f in goals
                )
            if k < D // 2:
                parents = {
                    y for f in incident(*x, -1) for y in incident(*f) if centers.get(y) == k + 1
                }
                assert len(parents) == 1
        assert label(point(*forced, 1)) == 4
    else:
        area = set(product(range(-2, 2), (-3, -2)))
        forced = (-1, -1)
        missed = (-1, -2)
        assert centers[(0, 0)] == 1
        if name == "seven":
            assert centers[(0, 1)] == 6 and label(point(*forced, 1)) == 4
            assert area - goals == {missed}
        else:
            assert centers[(0, 1)] == 2 and area <= goals
    if name != "eight":
        # Try the same shortcut as the first button on the interactive page.
        q, f = ((0, -1), (0, -1)) if name == "seven" else ((1, 3), (0, 3))
        assert q in incident(*missed) & incident(*f)
        assert max(centers.get(v, 0) for v in incident(*f)) == 1
        changed = [list(row) for row in board]
        for x, y in (point(*q), point(*f, 1), point(*missed, 1)):
            changed[x][y] = "#"
        after = walk(changed, source)
        assert after[point(*missed, 1)] == 19
        assert sum(v == D for v in after.values()) == len(goals) - 1

        # The three-by-two block forces the two outside corners of
        # the missing cell to have only target neighbors.
        block = set(product(range(missed[0] - 1, missed[0] + 2), (missed[1] - 1, missed[1])))
        assert block <= more and block - goals == {missed}
        for z in incident(*missed):
            if forced in incident(*z, -1):
                assert label(point(*z)) != 1
            else:
                assert incident(*z, -1) <= block
    got = (n, m, len(d), len(goals), len(more), len(area & goals), len(area & more))
    print(name, *got)
    assert got == expected
    return dict(
        name=name,
        source=source,
        D=D,
        base=base,
        board=board,
        area=sorted(area),
        missed=missed,
        forced=forced,
        marks=sorted(more),
        targets=sorted(goals),
    )


def main():
    if not __debug__:
        raise SystemExit("Enable assertions when checking examples.")
    cases = [audit(s) for s in SPECS]
    page = (ROOT / "lock.html").read_text(encoding="utf-8")
    raw = page.split('<script type="application/json" id="cases">')[1].split("</script>")[0]
    assert json.loads(raw) == json.loads(json.dumps(cases))


if __name__ == "__main__":
    main()
