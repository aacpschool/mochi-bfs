"""Read lifted diagrams and reconstruct a full board for each exact path."""

from pathlib import Path

HERE = Path(__file__).resolve().parent
START = {(0, 0), (1, -1), (2, 0)}


def near(p):
    i, j = p
    return ((i - 1, j - 1), (i - 1, j + 1), (i + 1, j - 1), (i + 1, j + 1))


def frame(w, h, b):
    return START | {
        (i, j)
        for i in range(1, 2 * w)
        for j in range(1 - 2 * b, 2 * (h - b))
        if not (i + j) % 2 and (i > 2 or j > 2)
    }


def bfs(board):
    # Independent check in ordinary rectangular coordinates.
    cells = {((x + y) // 2, (x - y) // 2) for x, y in board}
    dist = {(0, 0): 0}
    todo = [(0, 0)]
    for i, j in todo:
        for p in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
            if p in cells and p not in dist:
                dist[p] = dist[i, j] + 1
                todo.append(p)
    return {(x + y, x - y): d for (x, y), d in dist.items()}


def maps(source=HERE / "levels.txt"):
    with source.open() as data:
        for line in data:
            w, h, b, k, root = map(int, line.split())
            rows = []
            for _ in range(w * h):
                rows.append(
                    [None]
                    + [
                        list(map(int, next(data).split()))
                        for _ in range(int(next(data)))
                    ]
                )
            yield from paths(w, h, b, k, root, rows)


def paths(w, h, b, k, root, rows):
    labels = {}

    def walk(z, node):
        if z == w * h:
            assert node == 1
            yield (w, h, b, k), labels.copy()
            return
        pos = 2 * (z % w + 1), 2 * (z // w + 1 - b)
        row = rows[z][node]
        assert len(row) == k + 1
        for t, nxt in enumerate(row):
            if not nxt or (t == k and pos != (2, 0)):
                continue
            if t:
                labels[pos] = t
            yield from walk(z + 1, nxt)
            if t:
                del labels[pos]

    yield from walk(0, root)


def saturated(info, labels):
    w, h, b, k = info
    d = 2 * k + 1
    domain = frame(w, h, b)
    assert labels[(2, 0)] == k and labels.keys() <= domain
    assert all(1 <= t <= k and not x % 2 for (x, _), t in labels.items())
    board = {p: d + 1 - 2 * t for p, t in labels.items()}
    board[(0, 0)] = 0
    board[(1, -1)] = 1
    for p in domain - START:
        if not p[0] % 2:
            continue
        heights = {labels[q] for q in near(p) if q in labels}
        if heights == {1}:
            board[p] = d
        elif heights and max(heights) == min(heights) + 1:
            board[p] = d - 2 * min(heights)
    return board


def validate(info, labels):
    board = saturated(info, labels)
    assert board == bfs(board)
    for p in labels:
        t = board[p]
        assert any(
            board.get(q) == t + 1 and sum(board.get(r) == t for r in near(q)) == 1
            for q in near(p)
        )
    d = 2 * info[3] + 1
    return board, frozenset(p for p, t in board.items() if t == d)
