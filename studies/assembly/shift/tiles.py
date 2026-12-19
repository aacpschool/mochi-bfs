"""Read the original tiles and check the 42 by 60 comparison."""

from collections import Counter, deque
from functools import lru_cache
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O")

ROOT = Path(__file__).resolve().parent


def library():
    old = (ROOT.parent.parent / "crest/library.txt").read_text().splitlines()
    extra = (ROOT.parent / "braid/additions.txt").read_text().splitlines()
    assert len(old) == 4371 and len(extra) == 2
    return [""] + old + extra  # line numbers start at one


def decode(row):
    w, b, c, text = row.split()
    w, b, c = map(int, (w, b, c))
    positions = [(i, j) for i in range(1, w) for j in range(1 - b, c) if (i + j) % 2 == 0]
    bits = format(int(text, 16), "b").zfill(len(positions))
    assert len(bits) == len(positions)
    return w, b, c, {p for p, bit in zip(positions, bits) if bit == "1"}


def bfs(w, b, c, cells, *, connected=True):
    assert all(0 < i < w and -b < j < c and (i + j) % 2 == 0 for i, j in cells)
    assert {(i, j) for i, j in cells if i <= 2 and j <= 2} == {(1, -1), (2, 0)}
    dist = {(0, 0): 0}
    todo = deque(dist)
    while todo:
        i, j = todo.popleft()
        for p in ((i + 1, j + 1), (i + 1, j - 1), (i - 1, j + 1), (i - 1, j - 1)):
            if p in cells and p not in dist:
                dist[p] = dist[i, j] + 1
                todo.append(p)
    if connected:
        assert len(dist) == len(cells) + 1
    return dist


def measure(row):
    w, b, c, cells = decode(row)
    dist = bfs(w, b, c, cells)
    d = max(dist.values())
    flags = (
        (1, 3) not in cells,
        (3, -1) in cells and cells.isdisjoint([(3, -3), (3, 1), (4, 2)]),
        (3, 1 - b) not in cells,
        (w - 1, 1 - b) not in cells,
        (w - 1, c - 1) not in cells,
    )
    h = sum(int(flag) << j for j, flag in enumerate(flags))
    return (w, b, c, d, 0, h), sum(t == d for t in dist.values())


def comparison(rows):
    # The old upper estimate forgets all timing, entrance and flag tests.
    best = Counter()
    for row in rows[1:4372]:
        (w, b, c, *_), f = measure(row)
        assert w >= 10 and b + c >= 16
        best[w, b + c] = max(best[w, b + c], f)

    @lru_cache(None)
    def bound(w, h):
        top = best[w, h]
        if w >= 18:
            for u in range(10, h - 9, 2):
                a, b = bound(u, w - 2), bound(h - u, w)
                if a and b:
                    top = max(top, a + b)
        return top

    assert bound(42, 60) == 270
    assert measure(rows[625]) == ((42, 30, 30, 55, 0, 0), 270)
    # Three copies of A and one B, transformed into their final positions.
    a = decode(rows[2519])[3] - {(1, -1), (2, 0)}
    b = decode(rows[5])[3] - {(1, -1), (2, 0)}
    pieces = [
        {(22 - i, -14 - j) for i, j in a},
        {(22 + i, -14 - j) for i, j in a},
        {(20 - i, 14 + j) for i, j in a},
        {(20 + i, 12 + j) for i, j in b},
    ]
    # Distinct cells of the three stems, including the overall entry.
    spine = {(i, -(i % 2)) for i in range(1, 21)}
    spine |= {(21, -1), (21, 1), (22, -2), (20, 2)}
    spine |= {(22 - i % 2, -i) for i in range(3, 13)}
    spine |= {(21, -13), (23, -13), (20, -14), (24, -14)}
    spine |= {(20 - i % 2, i) for i in range(3, 11)}
    spine |= {(21, 11), (20, 12), (19, 13), (18, 14), (22, 12)}
    board = spine.union(*pieces)
    assert len(board) == len(spine) + sum(map(len, pieces))
    dist = bfs(42, 30, 30, board)
    assert max(dist.values()) == 55
    assert [sum(dist[p] == 55 for p in group) for group in pieces] == [64, 64, 64, 79]
    assert sum(d == 55 for d in dist.values()) == 271
    print("old family", bound(42, 60), "new", 271, "D", 55)
    old = bfs(*decode(rows[625]))
    assert len({p for p in dist if dist[p] == old.get(p) == 55}) == 233
    slots = [26, 28, 30, 34, 36, 38, 40]
    best_by_count = [0] * 8
    fewest = []
    for mask in range(128):
        opened = tuple(i for bit, i in enumerate(slots) if (mask >> bit) & 1)
        keep = board - {(i, 0) for i in slots if i not in opened}
        walked = bfs(42, 30, 30, keep, connected=False)
        assert all(dist[p] == t for p, t in walked.items())
        f = sum(t == 55 for t in walked.values())
        n = len(opened)
        best_by_count[n] = max(best_by_count[n], f)
        if f == 271 and n <= 5:
            fewest.append(opened)
    assert best_by_count == [261, 264, 266, 268, 270, 271, 271, 271]
    assert fewest == [(26, 30, 34, 36, 40), (26, 30, 34, 38, 40)]
    print("seven switches", *best_by_count, "minimum", *fewest)
    return board, pieces, spine


if __name__ == "__main__":
    comparison(library())
