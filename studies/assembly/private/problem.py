"""Keep a fixed prefix of tile 25. Generate corner domains for the last 17 steps."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "twenty"))

from fringe import around
from patch import bfs, boards, positions


def problem(cut=36):
    (w, b, c, d), old, new = boards()
    assert (w, b, c, d) == (42, 30, 32, 53)
    dist = bfs(w, b, c, old)
    fixed = {p: r for p, r in dist.items() if r <= cut}
    allowed = {
        p
        for row in positions(w, b, c)
        for p in row
        if p not in fixed and (p[0] > 2 or p[1] > 2)
    }
    possible = {p: {r} for p, r in fixed.items()}
    for r in range(cut + 1, d + 1):
        for p in allowed:
            if r % 2 != p[0] % 2:
                continue
            near = around(p)
            if any(q in fixed and fixed[q] < r - 1 for q in near):
                continue
            if any(r - 1 in possible.get(q, ()) for q in near):
                possible.setdefault(p, set()).add(r)
    # Only free cells can be deleted. A necessary one lies on a path to L_53.
    for r in range(d - 1, cut, -1):
        for p, a in possible.items():
            if r in a and not any(r + 1 in possible.get(q, ()) for q in around(p)):
                a.remove(r)
    corners = {
        p: a for p, a in possible.items() if p in allowed and p[0] % 2 == 0 and a
    }
    cells = []
    for j in range(-b, c + 1, 2):
        for i in range(0, w + 1, 2):
            p = i, j
            if p in corners:
                cells.append(1 + sum(1 << ((d + 1 - r) // 2) for r in corners[p]))
            elif fixed.get(p) == cut:
                cells.append(-((d + 1 - cut) // 2))
            else:
                cells.append(1)
    types = []
    for j in range(1 - b, c, 2):
        for i in range(1, w, 2):
            p = i, j
            if (
                p not in allowed
                or not any(q in corners for q in around(p))
                or any(fixed.get(q, cut) < cut for q in around(p))
            ):
                types.append(0)
            else:
                types.append(1 + int(dist.get(p) == d))
    assert types.count(2) == 280
    for points in (old, new):
        ds = bfs(w, b, c, points)
        assert {p: r for p, r in ds.items() if r <= cut} == fixed
        path = {p for p, t in ds.items() if t == d}
        for r in range(d, cut, -1):
            path.update(
                q
                for p in list(path)
                if ds[p] == r
                for q in around(p)
                if ds.get(q) == r - 1
            )
        assert all(ds[p] in possible[p] for p in path)
    width, height = w // 2 - 1, (b + c) // 2 - 1
    order = [
        (1 + (t % (width + 1)), 1 + t // (width + 1)) for t, a in enumerate(types) if a
    ]
    header = [
        1,
        width,
        height,
        0 if cut % 2 == 0 else (d - cut) // 2,
        len(corners),
        types.count(2),
    ]
    return " ".join(map(str, header + cells + types)) + "\n", order


if __name__ == "__main__":
    print(problem()[0], end="")
