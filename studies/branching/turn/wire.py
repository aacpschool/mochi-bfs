"""Print a folded equal-distance tree. S is the corner, T marks its ports."""

import argparse
from collections import deque
from math import comb


def port_count(depth, turns):
    return 2 * sum(comb(depth - 1, i) for i in range(turns + 1))


def build(depth, turns, pitch=4):
    """One cell at each port. The remaining rows of each tile can be supplied later."""
    assert 1 <= depth and 0 <= turns < depth and pitch >= 4 and pitch % 2 == 0
    slots = 1 << depth
    width, drop = slots * pitch, 2 * turns + 4
    mid = (slots - 1) * pitch // 2
    grid = [bytearray(width) for _ in range(drop + 1)]
    grid[0][: mid + 1] = b"\1" * (mid + 1)
    grid[1][mid] = grid[2][mid] = 1
    indices = []

    def visit(x, y, direction, size):
        if size == 1:
            indices.append(x // pitch)
            for row in range(y + 1, drop + 1):
                grid[row][x] = 1
            return
        length = size * pitch // 4
        for way in (-1, 1):
            z = y + 2 * (way == -direction)
            if z > drop - 2:
                continue
            if z != y:
                grid[y + 1][x] = 1
            end = x + way * length
            u, v = sorted((x, end))
            grid[z][u : v + 1] = b"\1" * (length + 1)
            visit(end, z, way, size // 2)

    visit(mid, 2, 0, slots)
    return grid, indices


def bfs(grid):
    """Return BFS information, including every unintended adjacency if there is any."""
    height, width = len(grid), len(grid[0])
    assert grid[0][0] == 1
    used = sum(map(sum, grid))
    q = deque([0])
    cells = bytearray().join(grid)
    distances = [-1] * len(cells)
    distances[0] = edges = seen = 0
    while q:
        a = q.popleft()
        seen += 1
        i, j = divmod(a, width)
        for b in (
            a - 1 if j else -1,
            a + 1 if j + 1 < width else -1,
            a - width if i else -1,
            a + width if i + 1 < height else -1,
        ):
            if b < 0 or not cells[b]:
                continue
            edges += 1
            if distances[b] < 0:
                distances[b] = distances[a] + 1
                q.append(b)
    assert seen == used and edges % 2 == 0
    return distances, edges // 2, used


def verify(depth, turns, pitch=4):
    grid, indices = build(depth, turns, pitch)
    # The top digit of i xor (i >> 1) records only the initial direction.
    expected = [
        i
        for i in range(1 << depth)
        if ((i ^ (i >> 1)) & ((1 << (depth - 1)) - 1)).bit_count() <= turns
    ]
    assert indices == expected and len(indices) == port_count(depth, turns)
    dist, edges, sites = bfs(grid)
    assert edges == sites - 1
    width, drop = len(grid[0]), len(grid) - 1
    goal = width - pitch + drop
    assert max(dist) == goal
    assert [j for j, d in enumerate(dist) if d == goal] == [
        drop * width + pitch * i for i in expected
    ]
    return grid, goal, sites, len(expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("depth", type=int)
    parser.add_argument("turns", type=int)
    parser.add_argument("--pitch", type=int, default=4)
    args = parser.parse_args()
    grid, goal, sites, hits = verify(args.depth, args.turns, args.pitch)
    print(
        "height",
        len(grid),
        "width",
        len(grid[0]),
        "sites",
        sites,
        "D",
        goal,
        "ports",
        hits,
    )
    for y, row in enumerate(grid):
        marker = "T" if y == len(grid) - 1 else "#"
        text = "".join(marker if x else "." for x in row)
        print(text if y else "S" + text[1:])


if __name__ == "__main__":
    main()
