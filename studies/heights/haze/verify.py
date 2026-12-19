"""Independent small-strip checks plus the new finite parts of the proof."""

import runpy
import sys
from itertools import pairwise, product
from pathlib import Path

import bounds
import paths


def thin(h, w, d):
    """Exact number at distance d for h=1 or 2, including unreachable d."""
    if d == 0:
        return 1
    if h == 1:
        return (d < w) + (2 * d < w)
    assert h == 2
    if d == 1:
        return min(3, w)
    u = (2 * d) // 3
    cost = (0, u, u + 1)
    return max(i + j for i, j in product(range(3), repeat=2) if cost[i] + cost[j] < w)


def exhaustive(h, w):
    n = h * w
    near = []
    for i in range(n):
        y, x = divmod(i, w)
        mask = 0
        for j in range(n):
            a, b = divmod(j, w)
            if abs(a - y) + abs(b - x) == 1:
                mask |= 1 << j
        near.append(mask)
    best = [0] * (n + 1)
    # Vertical and horizontal reflections let us start in the upper left half.
    for board in range(1 << n):
        for i in range((w + 1) // 2):
            layer = board & (1 << i)
            unseen = board
            d = 0
            while layer:
                best[d] = max(best[d], layer.bit_count())
                unseen ^= layer
                nxt = 0
                while layer:
                    nxt |= near[(layer & -layer).bit_length() - 1]
                    layer &= layer - 1
                layer = unseen & nxt
                d += 1
    predicted = [thin(h, w, d) for d in range(n + 1)]
    assert best == predicted, (h, w, best, predicted)


def related():
    """Also check examples using the constructions from loom and hem."""
    root = Path(__file__).resolve().parent.parent
    # loom/paths.py imports its own local bounds.py.
    sys.path.insert(0, str(root / "loom"))
    old = sys.modules.pop("bounds")
    try:
        loom = runpy.run_path(str(root / "loom/paths.py"))
    finally:
        sys.path.pop(0)
        sys.modules["bounds"] = old
    hem = runpy.run_path(str(root / "hem/paths.py"))
    print("h width_gain distance_gain_left distance_gain_right")
    for h in (3, 4, 5, 8, 9, *range(11, 35)):
        data = []
        for n in range(1, 6):
            if h < 11:
                masks, (x, y), (u, v) = loom["module"](h, n)
                w = len(masks)
                points = paths.cells([m >> 2 for m in masks])
                left, right = (x, y - 2), (u, v - 2)
                _, _, a, b = loom["TABLE"][h]
            else:
                length = 6 * (h + n)
                w = 2 * length + 14
                points = {
                    (x, y - 2) for x, y in hem["two"](h + 2, length, length) if y >= 2
                }
                left, right = (0, h - 1), (w - 1, h - 1)
                a, b = 2 * (h - 2), 3
            data.append((w, *paths.exits(points, (w - 1, 0), left, right)))
        (delta,) = {tuple(v - u for u, v in zip(s, t)) for s, t in pairwise(data)}
        assert delta[1] == delta[2] and b * delta[1] == a * delta[0]
        print(h, *delta)


def main():
    for h, end in [(1, 15), (2, 8)]:
        for w in range(1, end + 1):
            exhaustive(h, w)
        print(f"Checked all {h}-row boards through width {end}.")
    paths.check()
    bounds.check()
    if sys.argv[1:] == ["--related"]:
        related()


if __name__ == "__main__":
    main()
