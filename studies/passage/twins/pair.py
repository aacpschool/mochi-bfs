"""Two exits sharing an induced delay. Coordinates here are (column, row)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Pair:
    """One gap. Its exits are at (0, 2) and (width, 2)."""

    core: int
    height: int
    extra: int

    @property
    def width(self):
        return self.core + 40

    @property
    def tail(self):
        h = self.height
        return (2 * h // 3 + 2) * self.core + 3 * h + 23 + 2 * self.extra

    @property
    def duration(self):
        return self.tail + self.width - 20

    @classmethod
    def fit(cls, height, tail):
        h = (height - 15) // 6 * 6 + 3
        if h < 3 or tail % 2 or tail < 7 * h + 35:
            raise ValueError("Need height >=15 and even tail >= 7*core_height+35")
        q, r = divmod(tail - 3 * h - 23, 4 * h + 12)
        return cls(6 * q, h, r // 2)


class Pen:
    def __init__(self, grid, x=0, y=0, sign=1):
        self.grid, self.x, self.y, self.sign = grid, x, y, sign

    def shift(self, x, y, direction=1):
        return Pen(self.grid, self.x + self.sign * x, self.y + y, self.sign * direction)

    def spot(self, x, y):
        col, row = self.x + self.sign * x, self.y + y
        assert 0 <= col < len(self.grid[0]) and 0 <= row < len(self.grid)
        self.grid[row][col] = 1

    def line(self, *points):
        a, b = points[0]
        self.spot(a, b)
        for x, y in points[1:]:
            assert x == a or y == b
            while a != x or b != y:
                a += (a < x) - (a > x)
                b += (b < y) - (b > y)
                self.spot(a, b)


def diagonal(p, w, h):
    """Study 031, section 2.1. From (0,0) to (w+3,h+5)."""
    assert w >= 6 and w % 6 == 0 and h > 0 and h % 6 == 3
    for row in range(h):
        for col in range(w):
            if (col + row) % 3 != 2:
                p.spot(col + 2, row + 2)
    # Draw the bridge between successive bands on alternating sides.
    for s in range(0, w + h - 3, 3):
        if s % 6 == 0:
            if s < w:
                x = s + 3
                p.line((x, 2), (x, 0), (x + 3, 0), (x + 3, 2))
            else:
                y = s - w + 3
                p.line((w + 1, y), (w + 3, y), (w + 3, y + 3), (w + 1, y + 3))
        elif s < h:
            y = s + 3
            p.line((2, y), (0, y), (0, y + 3), (2, y + 3))
        else:
            x = s - h + 3
            p.line((x, h + 1), (x, h + 3), (x + 3, h + 3), (x + 3, h + 1))
    p.line((0, 0), (0, 3), (2, 3))
    p.line((w + 1, h), (w + 3, h), (w + 3, h + 5))


def draw_pair(p, gap):
    u, h, G = gap.core, gap.height, gap.width
    p.line((20, 0), (20, 2))
    diagonal(p.shift(20, 2), u, h)
    p.line((u + 23, h + 7), (u + 23, h + 9), (G // 2, h + 9), (G // 2, h + 11))
    p.line((4, h + 11), (G - 4, h + 11))
    for side in [p, p.shift(G, 0, -1)]:
        side.line((0, 2), (4, 2))
        y, left = 2, gap.extra
        while left > 0:
            tooth = min(10, left)
            side.line(
                (4, y), (4 + tooth, y), (4 + tooth, y + 2), (4, y + 2), (4, y + 4)
            )
            left -= tooth
            y += 4
        assert y <= h + 11
        side.line((4, y), (4, h + 11))


def gap_board(height, tail):
    gap = Pair.fit(height, tail)
    grid = [bytearray(gap.width + 1) for _ in range(height)]
    p = Pen(grid)
    p.line((0, 0), (gap.width, 0))
    draw_pair(p, gap)
    return grid, gap


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("height", type=int, nargs="?", default=15)
    parser.add_argument("tail", type=int, nargs="?", default=68)
    args = parser.parse_args()
    board, pair = gap_board(args.height, args.tail)
    print("width", pair.width, "delay", pair.duration, "extra", pair.extra)
    for y, row in enumerate(board):
        print(
            "".join(
                "S"
                if y == 0 and x == 20
                else "T"
                if y == 2 and x in (0, pair.width)
                else "."
                if val
                else "#"
                for x, val in enumerate(row)
            )
        )
