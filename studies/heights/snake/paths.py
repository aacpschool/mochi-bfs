"""Construct a single induced path on a rectangle. # means selected."""

import json
from argparse import ArgumentParser
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable assertions")

HERE = Path(__file__).resolve().parent
BOOK = json.loads((HERE / "book.json").read_text())
TABLE = BOOK["table"]


def target(h, w):
    assert min(h, w) >= 33
    n = 2 * (h * w - h - w) + TABLE[h % 6][w % 6]
    assert n % 3 == 0
    return n // 3


def recipe(h, w):
    assert 33 <= h <= w
    options = BOOK["maps"][f"{h % 6}{w % 6}"]
    return max(t for t in options if t[0] <= w - h)


def generate(h, w, *, detour=True):
    if h > w:
        grid = generate(w, h, detour=detour)
        return ["".join(line) for line in zip(*grid)]
    _, mask, p, r, patch, *corners = recipe(h, w)
    top, left, bottom, right = map(int, mask)
    # Interior in local coordinates 0..a by 0..b, inclusive.
    a = w - 5 - 2 * (left + right)
    b = h - 5 - 2 * (top + bottom)

    def cap(t, j, par, far, length):
        # The two internal ports are at offsets 0 and 3.
        start = 3 * par + r + (-length if far else 1)
        u = (t - start) % 6
        if j == 1:
            return u in (0, 2 if far else 1, 3)
        if j == 2:
            return 1 - far <= u <= 3 - far
        if j == 3:
            return not (1 - far <= u <= 3 - far)
        assert j == 4
        return u != 5 - far

    def selected(i, j):
        s = min(i, w - 1 - i)
        t = min(j, h - 1 - j)
        if max(s, t) < 10:
            corner = int(i >= w - 10) + 2 * int(j >= h - 10)
            return (BOOK["corners"][corners[corner]][s] >> t) & 1
        x, y = i - 2 - 2 * left, j - 2 - 2 * top
        if y < 0:
            return cap(x, -y, p, 0, 0)
        if y > b:
            return cap(x, y - b, 1 - p, 1, b)
        if x < 0:
            return cap(y, -x, 1 - p, 0, 0)
        if x > a:
            return cap(y, x - a, p, 1, a)
        return (x + y - r) % 3 != 2

    board = [bytearray(selected(i, j) for i in range(w)) for j in range(h)]
    if patch and detour:
        assert top == 1 and w - h >= 12
        for i, (old, new) in enumerate(zip([5, 13, 3], [7, 8, 14]), h - 5):
            assert sum(board[j][i] << j for j in range(4)) == old
            for j in range(4):
                board[j][i] = (new >> j) & 1
    return ["".join("#" if v else "." for v in row) for row in board]


def check(board):
    """Walk from one endpoint and certify there is no shortcut or cycle."""
    h, w = len(board), len(board[0])
    grid = bytearray((w + 2) * (h + 2))
    for y, row in enumerate(board, 1):
        assert len(row) == w and set(row) <= {".", "#"}
        i = y * (w + 2) + 1
        grid[i : i + w] = bytes(row, "ascii").replace(b"#", b"\1").replace(b".", b"\0")
    n = grid.count(1)
    ends = []
    for i, v in enumerate(grid):
        if not v:
            continue
        degree = grid[i - 1] + grid[i + 1] + grid[i - w - 2] + grid[i + w + 2]
        assert 1 <= degree <= 2
        if degree == 1:
            ends.append(i)
    a, b = ends
    count = 1
    while a != b:
        grid[a] = 0
        if grid[a - 1]:
            a -= 1
        elif grid[a + 1]:
            a += 1
        elif grid[a + w + 2]:
            a += w + 2
        else:
            assert grid[a - w - 2]
            a -= w + 2
        count += 1
    assert count == n == target(h, w)
    return [(i % (w + 2) - 1, i // (w + 2) - 1) for i in ends]


def disconnected(board, ends):
    """Before the three-column switch, certify one path plus one cycle."""
    left = {
        (x, y)
        for y, row in enumerate(board)
        for x, value in enumerate(row)
        if value == "#"
    }
    assert len(left) == target(len(board), len(board[0]))

    def neighbours(x, y):
        return {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)}

    for v in left:
        assert len(left & neighbours(*v)) == (1 if v in ends else 2)

    def walk(v):
        stack = [v]
        left.remove(v)
        for p in stack:
            for q in neighbours(*p) & left:
                stack.append(q)
                left.remove(q)
        return len(stack)

    path = walk(ends[0])
    assert ends[1] not in left and left
    cycle = walk(next(iter(left)))
    assert not left
    return path, cycle


def output(h, w):
    board = generate(h, w)
    (x, y), _ = check(board)
    board[y] = board[y][:x] + "S" + board[y][x + 1 :]
    return f"{h} {w}\n" + "\n".join(board)


def tests():
    assert len(BOOK["maps"]) == 36
    assert len(TABLE) == 6 and list(map(list, zip(*TABLE))) == TABLE
    assert min(map(min, TABLE)) == 33
    assert min(v for i, row in enumerate(TABLE) if i != 2 for v in row) >= 35
    for tile in BOOK["corners"]:
        assert len(tile) == 10 and all(0 <= m < 1024 for m in tile)
    for options in BOOK["maps"].values():
        assert all(0 <= m[0] < 60 for m in options)
        assert len({m[0] for m in options}) == len(options)
    count = 0
    patches = 0
    used = set()
    for h in range(33, 66):
        for d in range(66):
            w = h + d
            used.add((h % 6, w % 6, recipe(h, w)[0]))
            ends = check(generate(h, w))
            if recipe(h, w)[4]:
                path, cycle = disconnected(generate(h, w, detour=False), ends)
                patches += 1
                if (h, w) == (36, 48):
                    print("36 48 before", path, cycle)
                    assert (path, cycle) == (979, 130)
            count += 1
    assert len(used) == sum(map(len, BOOK["maps"].values()))
    for h, w in [
        (33, 33),
        (36, 48),
        (38, 38),
        (50, 79),
        (256, 256),
        (258, 400),
        (509, 321),
        (1000, 1000),
    ]:
        ends = check(generate(h, w))
        print(h, w, target(h, w), *ends)
    print(
        f"Verified {count} representatives, {len(used)} recipes, {patches} detours, {len(BOOK['corners'])} corners."
    )


def main():
    parser = ArgumentParser()
    parser.add_argument("size", type=int, nargs="*")
    parser.add_argument(
        "--count", action="store_true", help="print only the last round"
    )
    args = parser.parse_args()
    if not args.size and not args.count:
        tests()
    elif len(args.size) == 2 and min(args.size) >= 33:
        print(target(*args.size) if args.count else output(*args.size))
    else:
        parser.error("Supply both dimensions, each at least 33, or neither.")


if __name__ == "__main__":
    main()
