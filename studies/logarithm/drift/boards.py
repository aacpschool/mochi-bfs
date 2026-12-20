"""Align two mirror images or one long strip to a chosen BFS distance."""

import sys
from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from studies.heights.frost.plant import assemble, bfs, dump, latest, zig
from studies.logarithm.gale.verify import layout

if not __debug__:
    raise RuntimeError("Enable assertions")

# height, span per arm, successive geometric ratios
CASES = [
    (33, 660, ("1/2",)),
    (34, 1200, ("2/3",)),
    (35, 2400, ("4/5",)),
    (33, 4200, ("1/2", "1/2")),
    (34, 9400, ("2/3", "1/2")),
]


def corner(h, span, ratios):
    grid, targets, _, _ = layout(h, span, list(map(Fraction, ratios)), 10, 12)
    cells = {(x, y) for y, row in enumerate(grid) for x, u in enumerate(row) if u}
    dist = bfs(cells, (0, 0))
    d = span + 4
    assert cells == dist.keys() and {u for u, t in dist.items() if t == d} == targets
    return {v: t for v, t in dist.items() if t <= d}, d


def stem(h, g):
    """Walk away from the split, leaving x=g-1 empty below the top row."""
    assert g >= 3
    x = 0
    for y in range(2, h, 2):
        yield x, y - 1
        cols = range(g - 1) if x == 0 else reversed(range(g - 1))
        for x in cols:
            yield x, y


def double(h, a, g, tip, d, D):
    """Mirror a corner board of width a. The first prefix cell touches the split."""
    center = a - 1 + g
    w = 2 * center + 1
    pre = D - d - g
    wire = list(stem(h, g))
    assert 0 <= pre <= len(wire)
    dist = {(center + x, y): pre - i - 1 for i, (x, y) in enumerate(wire[:pre])}
    dist.update({(center + x, 0): pre + abs(x) for x in range(1 - g, g)})
    for sign in [-1, 1]:
        dist.update(
            {(center + sign * (g + x), y): pre + g + t for (x, y), t in tip.items()}
        )
    assert len(dist) == 2 * len(tip) + 2 * g - 1 + pre
    (root,) = [v for v, t in dist.items() if t == 0]
    assert all(0 <= x < w and 0 <= y < h for x, y in dist)
    assert bfs(dist, root) == dist and max(dist.values()) == D
    return dist


def single(h, w, a, tip, d, D):
    rows = ["".join("#" if (x, y) in tip else "." for x in range(a)) for y in range(h)]
    count = sum(t == d for t in tip.values())
    dist, length = assemble(h, w, ("r", d, count, rows), latest(h, w) - 1 - D)
    assert length == D - d and len(dist) == len(tip) + length
    return dist


def dimensions(i):
    h, s, _ = CASES[i]
    g = (6 * (2 * s + 2) + h - 1) // h + 3
    w = 2 * s + 1 + 2 * g
    last = (2 * s + 4) + len(zig(h, 2 * g - 3)) + 6
    return h, w, g, (s + 4 + g, 4 * s + 3, 4 * s + 4, last)


def draw(i, D):
    h, s, ratios = CASES[i]
    _, w, g, cuts = dimensions(i)
    if not cuts[0] <= D <= cuts[-1]:
        raise ValueError(f"Choose a distance in [{cuts[0]}, {cuts[-1]}]")
    if D < cuts[2]:
        tip, d = corner(h, s, ratios)
        dist = double(h, s + 1, g, tip, d, D)
    else:
        tip, d = corner(h, 2 * s, ratios)
        dist = single(h, w, 2 * s + 1, tip, d, D)
    return h, w, dist


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("case", type=int, choices=range(len(CASES)), nargs="?")
    p.add_argument("distance", type=int, nargs="?")
    args = p.parse_args()
    if args.case is None or args.distance is None:
        print("id H W distance-min last-double first-single distance-max")
        for i in range(len(CASES)):
            h, w, _, cuts = dimensions(i)
            print(i, h, w, *cuts)
        return
    D = args.distance
    h, w, dist = draw(args.case, D)
    print(
        "round",
        D + 1,
        "score",
        sum(t == D for t in dist.values()),
        "extra",
        len(dist) - 1 - D,
        "k",
        latest(h, w) - 1 - D,
        file=sys.stderr,
    )
    print(dump(h, w, dist))


if __name__ == "__main__":
    main()
