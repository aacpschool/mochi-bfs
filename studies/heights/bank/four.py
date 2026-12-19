"""Four-row ladders. Positions are (column, row), starting at (0, 0)."""

from collections import deque


def bfs(grid, source):
    n = len(grid[0])
    h = len(grid)
    assert grid[source[1]][source[0]]
    dist = {source: 0}
    parent = {}
    todo = deque([source])
    while todo:
        p = todo.popleft()
        x, y = p
        for q in ((x + 1, y), (x, y + 1), (x - 1, y), (x, y - 1)):
            a, b = q
            if 0 <= a < n and 0 <= b < h and grid[b][a] and q not in dist:
                parent[q] = p
                dist[q] = dist[p] + 1
                todo.append(q)
    return dist, parent


def ladder(grid, c, t):
    """From (c,2), use t steps, ending at two targets one column apart."""
    assert t >= 1
    turns = (t - 1) // 3
    m = t - 1 - turns
    assert c >= m + 1
    y = 2
    for i in range(m + 1):
        grid[y][c - i] = 1
        if i < 2 * turns and i % 2 == 0:
            y = 5 - y
            grid[y][c - i] = 1
    grid[y][c - m - 1] = grid[5 - y][c - m] = 1
    return (c - m - 1, y), (c - m, 5 - y)


def board(width):
    grid = [bytearray(width) for _ in range(4)]
    grid[0][:] = b"\1" * width
    target = {(width - 1, 0)}
    taps = []
    r = 3
    while True:
        c = width - 1 - r
        t = r - 2
        m = t - 1 - (t - 1) // 3
        if c < m + 1:
            break
        grid[1][c] = 1
        left, right = ladder(grid, c, t)
        taps.append((r, c, left, right))
        target.update([left, right])
        r += m + 3
    return grid, target, taps


def plate(switches):
    """One late left exit. Switch rows at every second column."""
    w = 2 * switches + 1
    grid = [bytearray(w) for _ in range(4)]
    grid[0][:] = b"\1" * w
    grid[1][-1] = 1
    y = 2
    for x in range(w - 1, -1, -1):
        grid[y][x] = 1
        if x and x % 2 == 0:
            y = 5 - y
            grid[y][x] = 1
    return grid, (0, y)


def check():
    for k in range(1, 100):
        grid, port = plate(k)
        d, _ = bfs(grid, (0, 0))
        assert len(d) == sum(map(sum, grid))
        assert (d[2 * k, 0], d[port] - 2 * k) == (2 * k, 3 * k + 2)
    print("ladders", 99)
    for w in [*range(1, 257), 1024, 8192, 65536]:
        grid, goals, taps = board(w)
        d, _ = bfs(grid, (0, 0))
        assert len(d) == sum(map(sum, grid)) and max(d.values()) == w - 1
        assert {p for p, r in d.items() if r == w - 1} == goals
        if w in (31, 256, 1024, 8192, 65536):
            print("width", w, "taps", len(taps), "goals", len(goals))
    print("drawings", 259)


if __name__ == "__main__":
    check()
