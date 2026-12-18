"""Read each of the nine diagrams and verify the distances in Cartesian coordinates."""

from collections import Counter, deque
from itertools import product
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable assertions")

HERE = Path(__file__).resolve().parent
ROWS = [[(i, j) for j in range(-19, 20) if (i - j) % 2 == 0] for i in range(1, 30)]
EARLY = {(i, 0) for i in range(2, 16, 2)} | {(16, -2), (14, 2)}
ENDS = {(16, -4), (14, 4)}
TRUNK = EARLY | ENDS


def near(v):
    return {(v[0] + a, v[1] + b) for a, b in product((-1, 1), repeat=2)}


def option(r, s, choice):
    root = (2 * r, 6 * s)
    outer = (2 * r - 2, 6 * s)
    inner = (2 * r - 2, 4 * s)
    return [{root}, {outer}, {outer, inner}][choice]


def distances(rows):
    assert len(rows) == len(ROWS)
    board = set()
    for row, points in zip(rows, ROWS):
        assert len(row) == len(points) and set(row) <= {"#", "."}
        board.update(v for v, char in zip(points, row) if char == "#")
    assert {v for v in board if v[0] <= 2 and v[1] <= 2} == {(1, -1), (2, 0)}
    cells = {((i + j) // 2, (i - j) // 2) for i, j in board}
    d = {(0, 0): 0}
    q = deque(d)
    while q:
        x, y = q.popleft()
        for v in ((x, y - 1), (x, y + 1), (x - 1, y), (x + 1, y)):
            if v in cells and v not in d:
                d[v] = d[x, y] + 1
                q.append(v)
    assert len(d) == len(board) + 1 and max(d.values()) == 37
    return {(x + y, x - y): t for (x, y), t in d.items()}


def read():
    boards = (HERE / "boards.txt").read_text().strip().split("\n\n")
    assert len(boards) == 9
    return [board.splitlines() for board in boards]


def choices(r, s):
    inner = [set(), {(2 * r - 2, 4 * s)}, {(2 * r + 2, 4 * s)}]
    for down, mid, up in product(range(2), repeat=3):
        outer = {(2 * r + 2 * dx, 6 * s) for dx, on in [(1, down), (0, mid), (-1, up)] if on}
        for group in inner:
            yield frozenset(outer | group)


def extend(starts):
    levels = {(i, 0): i for i in range(2, 16, 2)}
    levels.update({(16, -2): 16, (14, 2): 16, (16, -4): 18, (14, 4): 18})
    levels.update(dict.fromkeys(starts, 20))
    board = set(levels) | {(1, -1)}
    for face in (v for row in ROWS[::2] for v in row if v[0] > 1 or v[1] > 2):
        times = {levels[t] for t in near(face) if t in levels}
        if times and max(times) - min(times) == 2:
            board.add(face)
    i, j = max(starts, key=lambda v: (abs(v[1]), v[0], v[1]))
    s = 1 if j > 0 else -1
    # The first step from a lone inner branch must avoid its own outer corner.
    if abs(j) == 4:
        sign = 1 if i > (14 if s > 0 else 16) else -1
        board.update(((i + sign, j + s), (i + 2 * sign, j + 2 * s)))
        i, j = i + 2 * sign, j + 2 * s
        turns = 1
    else:
        turns = 2
    while abs(j) < 18:
        board.update(((i - 1, j + s), (i, j + 2 * s)))
        j += 2 * s
    for _ in range(turns):
        board.update(((i + 1, j + s), (i + 2, j)))
        i += 2
    board.add((i + 1, j + s))
    return ["".join("#" if v in board else "." for v in row) for row in ROWS]


def allcases():
    seen = set()
    for a, b in product(choices(8, -1), choices(7, 1)):
        starts = a | b
        if not starts:
            continue
        assert starts not in seen
        d = distances(extend(starts))
        assert all(d[p] < 18 for p in EARLY)
        assert {v for v in d if d[v] == 18} == ENDS
        assert {v for v in d if d[v] == 20} == starts
        assert sum(t == 37 for t in d.values()) == 1
        seen.add(starts)
    counts = Counter(map(len, seen))
    assert [counts[t] for t in range(1, 9)] == [10, 43, 104, 155, 146, 85, 28, 4]
    print(
        "All",
        len(seen),
        "nonempty L20 choices realized. By size:",
        *[counts[t] for t in range(1, 9)],
    )
    assert len(seen) == 575


def examples():
    boards = read()
    assert boards[8] == (HERE / "both.txt").read_text().splitlines()
    data = (HERE / "lantern.html").read_text().split('id="data">')[1].split("</script>")[0]
    assert json.loads(data) == boards
    sets = {}
    for a, b in product(range(3), repeat=2):
        d = distances(boards[3 * a + b])

        def layer(t):
            return {v for v in d if d[v] == t}

        assert all(d[v] < 18 for v in EARLY)
        assert layer(18) == ENDS
        assert layer(20) == option(8, -1, a) | option(7, 1, b)
        assert layer(22) == {(16, -8), (14, 8)}
        assert not any((x, 0) in d for x in range(16, 30, 2))
        last = layer(37)
        missing = int(a != 0) + int(b != 0)
        assert len(last) == 131 - missing
        sets.setdefault((bool(a), bool(b)), last)
        assert sets[(bool(a), bool(b))] == last
        assert len(last - sets[False, False]) == 4 * missing
        assert len(sets[False, False] - last) == 5 * missing
        print(a, b, "L20", sorted(layer(20)), "F", len(last))
    assert len(set(map(frozenset, sets.values()))) == 4
    print("Verified nine diagrams and their offline copies.")
    early = distances((HERE / "early.txt").read_text().splitlines())
    assert early == distances(boards[1]) | {(12, 4): 18}
    assert early == distances(boards[2]) | {(13, 3): 17, (12, 4): 18}
    print("Verified the single-cell change at (12, 4) in the relaxed L18 example.")
    allcases()


if __name__ == "__main__":
    examples()
