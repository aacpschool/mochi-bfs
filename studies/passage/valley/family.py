"""A width-indexed family. The integer slope m is k/g in the asymptotic argument."""

import sys
from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "twins"))
from pair import Pair, Pen, draw_pair


@dataclass(frozen=True)
class Branch:
    x: int  # Start of a child going left
    span: int
    pair: Pair | None

    @property
    def tap(self):
        return self.x + (20 if self.pair else 0)


def branches(h, w, m):
    """Use odd h rows, columns 0..w, even span w, positive integer m."""
    assert h >= 1 and h % 2 and w >= 2 and w % 2 == 0 and m >= 1
    if h == 1:
        return
    if h < 15:
        length = w // 2
        while length >= 6:
            t = 2 * (length // 2) - 4
            yield Branch(w - t - 2, t, None)
            length //= 2
        return

    d = 6 * ((h - 15) // 6) + 3
    ratio = Fraction(2 * d + 6, 2 * d + 9)  # exp(-d_j)
    raw = w * (1 - ratio**m) / 2
    spans = []
    while raw >= 4 * h + 2:
        spans.append(2 * (raw // 2) - 4 * h)
        raw *= ratio ** (m + 1)
    gaps = []
    tail = 7 * d + 35
    for t in reversed(spans):
        gap = Pair.fit(h, tail)
        gaps.append(Branch(w - tail - t - gap.width, t, gap))
        tail += 2 * t + gap.width + 2
    assert not gaps or tail <= w
    yield from reversed(gaps)


@cache
def counts(h, w, m):
    """Number of terminal cells grouped by the number of choices made."""
    total = [1] + [0] * (h // 2)
    for arm in branches(h, w, m):
        for depth, n in enumerate(counts(h - 2, arm.span, m)):
            total[depth + 1] += n * (2 if arm.pair else 1)
    return tuple(total)


def build(h, w, m=1):
    grid = [bytearray(w + 1) for _ in range(h)]
    goals = []

    def draw(p, height, width, depth):
        p.line((0, 0), (width, 0))
        goals.append((p.shift(width, 0).x, p.y, depth))
        for arm in branches(height, width, m):
            if arm.pair:
                draw_pair(p.shift(arm.x, 0), arm.pair)
                draw(
                    p.shift(arm.x + arm.pair.width, 2), height - 2, arm.span, depth + 1
                )
            else:
                p.line((arm.x, 0), (arm.x, 2))
            draw(p.shift(arm.x, 2, -1), height - 2, arm.span, depth + 1)

    draw(Pen(grid), h, w, 0)
    return grid, goals


if __name__ == "__main__":
    for h, w, m in ((5, 128, 1), (15, 2000, 1), (17, 4000, 2), (21, 50000, 3)):
        by_depth = counts(h, w, m)
        print(
            "height",
            h,
            "span",
            w,
            "m",
            m,
            "total",
            sum(by_depth),
            "by depth",
            *by_depth,
        )
