"""A small, exact example of stopping by span. Wires and gaps use twins and valley."""

import sys
from collections import Counter
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "studies/passage/valley")]
from family import Pen, branches, draw_pair

# isort: split
from wire import ports


def plan(height, span, slope, cutoff, pitch):
    """Return only pairs with at least one usable continuation."""
    assert height % 2 == 1 and span % 2 == 0 and pitch >= 4 and pitch % 2 == 0
    assert cutoff >= pitch
    drop = max(4, 2 + 2 * ((cutoff // pitch) - 1).bit_length())

    @cache
    def choose(h, w):
        if w < pitch or h < drop + 3:
            return None
        if w <= cutoff:
            return ()
        if h < 15:
            return None
        children = []
        for arm in branches(h, w, slope):
            group = choose(h - 2, arm.span)
            if group is not None:
                children.append((arm, group))
        return tuple(children) or None

    return drop, choose(height, span)


def draw(height, span, slope, cutoff, pitch=8):
    drop, tree = plan(height, span, slope, cutoff, pitch)
    if tree is None:
        raise ValueError("No terminal fits with these parameters.")
    grid = [bytearray(span + 1) for _ in range(height)]
    goals = []
    leaves = Counter()

    def trace(p, w, node, depth):
        if not node:
            leaves[depth] += 1
            for entry in ports(p, w, pitch, drop):
                for x in range(3):
                    for y in range(3):
                        entry.spot(x, y)
                    goals.append((entry.x + entry.sign * x, entry.y + 2 - x))
            return
        # Only the portion up to the last surviving branch is needed.
        p.line((0, 0), (node[-1][0].tap, 0))
        for arm, child in node:
            draw_pair(p.shift(arm.x, 0), arm.pair)
            trace(p.shift(arm.x, 2, -1), arm.span, child, depth + 1)
            trace(p.shift(arm.x + arm.pair.width, 2), arm.span, child, depth + 1)

    trace(Pen(grid), span, tree, 0)
    return grid, span + drop - pitch + 2, goals, leaves


if __name__ == "__main__":
    from studies.passage.valley.verify import bfs

    for spec in ((25, 9000, 3, 256), (31, 48000, 4, 512), (37, 100000, 5, 256)):
        g, D, target, log = draw(*spec)
        distances, cells, edges = bfs(g)
        assert len(cells) == sum(map(sum, g))
        assert max(distances) == D + 2
        hits = {i for i in cells if distances[i] == D}
        assert len(hits) == len(target)
        assert hits == {y * (spec[1] + 1) + x for x, y in target}
        assert len(log) >= 2
        print(*spec, "D", D, "goals", len(hits), "leaves by depth", sorted(log.items()))
