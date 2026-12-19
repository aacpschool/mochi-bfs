"""Independent adjacency and distance checks for shared delays and their compositions."""

from array import array
from collections import deque

from pair import gap_board
from wire import Pen, build, ports


def bfs(board, start=0):
    m, n = len(board), len(board[0])
    cells = bytearray().join(board)
    d = array("i", [-1]) * len(cells)
    assert cells[start]
    q = deque([start])
    d[start] = 0
    edges = seen = 0
    while q:
        i = q.popleft()
        seen += 1
        x = i % n
        for j in (i - 1 if x else -1, i + 1 if x + 1 < n else -1, i - n, i + n):
            if j < 0 or j >= n * m or not cells[j]:
                continue
            edges += 1
            if d[j] < 0:
                d[j] = d[i] + 1
                q.append(j)
    assert seen == sum(cells) and edges % 2 == 0
    return d, seen, edges // 2


def check_gaps():
    count = vertices = 0
    for h in range(3, 46, 6):
        stride = 4 * h + 12
        for multiple in (1, 2, 5):
            for extra in range(stride // 2):
                tail = multiple * stride + 3 * h + 23 + 2 * extra
                height = h + 12 + extra % 6
                board, gap = gap_board(height, tail)
                n = gap.width + 1
                d, total, e = bfs(board, 20)
                assert total == e + 1
                assert gap.height == h and gap.core == 6 * multiple
                assert gap.tail == tail and gap.extra == extra
                assert d[2 * n] == d[3 * n - 1] == tail + n - 1 - 20
                assert max(d) == gap.duration
                count += 1
                vertices += total
    print("gaps", count, "vertices", vertices)


def check_ports():
    count = leaves = vertices = 0
    for q in range(1, 194):
        # Independently enumerate the possible word lengths, pruning by direction changes.
        def walk(n, sign=0, turns=0):
            if n == 1:
                yield turns
                return
            small = n // 2
            for step in (-1, 1):
                m = small if sign == step or (not sign and step == -1) else n - small
                yield from walk(m, step, turns + int(step == -sign))

        expected = list(walk(q))
        assert len(expected) == q
        for changes in range(max(1, (q - 1).bit_length())):
            drop = 4 + 2 * changes
            pitch = 4 if changes % 2 else 6
            w = q * pitch + 2 * (q % 2)
            board = [bytearray(w + 1) for _ in range(drop + 1)]
            goals = [p.x for p in ports(Pen(board), w, pitch, drop)]
            assert goals == [
                w - q * pitch + i * pitch
                for i, d in enumerate(expected)
                if d <= changes
            ]
            d, n, e = bfs(board)
            assert e + 1 == n
            assert all(d[drop * (w + 1) + x] == w - pitch + drop for x in goals)
            assert all(
                d[drop * (w + 1) + x] < 0 or d[drop * (w + 1) + x] == w - pitch + drop
                for x in range(w + 1)
            )
            count += 1
            leaves += len(goals)
            vertices += n
    print("folds", count, "ports", leaves, "vertices", vertices)


def check_composed():
    examples = [
        (15, 224, ((1, 1),), 12),
        (23, 640, ((1, 1),), 12),
        (30, 1300, ((1, 1, 1),), 12),
        (33, 4000, ((1, 1, 1), (2, 1)), 12),
        (48, 15000, ((2, 1, 2), (2, 2), (1, 1)), 12),
        (51, 32640, ((6, 3, 1, 2), (3, 1, 1), (1, 1), (1, 1)), 16),
    ]
    for i in range(50):
        examples.append(
            (
                27 + i % 12,
                2264 + 74 * i,
                ((1 + i % 3, 1 + (i // 3) % 3, 1 + i % 2), (1, 1)),
                6 + 2 * (i % 4),
            )
        )
    for tiled, limit in ((False, None), (True, None), (True, 8)):
        nodes = links = goals = gaps = 0
        biggest = 0
        for h, w, ratios, pitch in examples:
            grid, targets, time, pairs = build(h, w, ratios, pitch, tiled, limit)
            assert pairs > 0
            d, n, e = bfs(grid)
            leaves = len(targets) // (3 if tiled else 1)
            assert len(set(targets)) == len(targets)
            assert all(d[y * (w + 1) + x] == time for x, y in targets)
            assert max(d) == time + (2 if tiled else 0)
            assert e == n - 1 + (leaves * 4 if tiled else 0)
            nodes += n
            links += e
            goals += len(targets)
            gaps += pairs
            biggest = max(biggest, pairs)
        print(
            "limited" if limit else "tiles" if tiled else "ports",
            len(examples),
            "pairs",
            gaps,
            "largest",
            biggest,
            "vertices",
            nodes,
            "edges",
            links,
            "goals",
            goals,
        )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    check_gaps()
    check_ports()
    check_composed()
