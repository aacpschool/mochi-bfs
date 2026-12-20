"""Compute possible distances and split the available corners into components."""

from itertools import product

from patch import bfs, boards, positions


def around(p):
    i, j = p
    return [(i + u, j + v) for u, v in product((-1, 1), repeat=2)]


def regions(points):
    remaining = set(points)
    while remaining:
        group = [min(remaining)]
        remaining.remove(group[0])
        for i, j in group:
            for x, y in product((-2, 0, 2), repeat=2):
                p = i + x, j + y
                if p in remaining:
                    group.append(p)
                    remaining.remove(p)
        yield set(group)


def problem(steps):
    (w, b, c, d), old, _ = boards()
    dist = bfs(w, b, c, old)
    cut = d - steps
    fixed = {p: t for p, t in dist.items() if t <= cut}
    allowed = {
        p for row in positions(w, b, c) for p in row if p not in fixed and (p[0] > 2 or p[1] > 2)
    }

    # Necessary conditions only. Keep even corners even if they lead to no target.
    possible = {p: {t} for p, t in fixed.items()}
    for r in range(cut + 1, d + 1):
        for p in allowed:
            if p[0] % 2 != r % 2:
                continue
            near = around(p)
            if any(q in fixed and fixed[q] < r - 1 for q in near):
                continue
            if any(r - 1 in possible.get(q, ()) for q in near):
                possible.setdefault(p, set()).add(r)
    assert all(t in possible[p] for p, t in dist.items())
    corners = {p for p in allowed if p in possible and not p[0] % 2}
    faces = {p for p in allowed if p[0] % 2 and all(fixed.get(q, cut) >= cut for q in around(p))}
    groups = list(regions(corners))
    answer = [len(groups)]
    seen = set()

    for group in groups:
        xx, yy = zip(*group)
        turn = max(xx) - min(xx) > max(yy) - min(yy)
        if turn:
            xx, yy = yy, xx
        width = (max(xx) - min(xx)) // 2 + 1
        height = (max(yy) - min(yy)) // 2 + 1

        leftmost, topmost = min(xx), min(yy)

        def point(x, y, left=leftmost, top=topmost, transpose=turn):
            u, v = left + x - 2, top + y - 2
            return (v, u) if transpose else (u, v)

        # One row/column of padding on each side holds fixed initial signals or zero.
        cells = []
        for y in range(height + 2):
            for x in range(width + 2):
                p = point(2 * x, 2 * y)
                if p in group:
                    mask = 1 + sum(1 << ((d + 1 - t) // 2) for t in possible[p])
                    assert mask < 256 and 1 <= x <= width and 1 <= y <= height
                    cells.append(mask + 256 * (p in old))
                elif fixed.get(p) == cut:
                    cells.append(-((d + 1 - cut) // 2))
                else:
                    cells.append(1)
        types = []
        for y in range(1, height + 2):
            for x in range(1, width + 2):
                p = point(2 * x - 1, 2 * y - 1)
                if p not in faces or group.isdisjoint(around(p)):
                    types.append(0)
                else:
                    assert p not in seen and corners.intersection(around(p)) <= group
                    seen.add(p)
                    types.append(1 + int(p in old) + int(dist.get(p) == d))

        # An even first free layer already has a predecessor in the fixed odd layer.
        initial = steps // 2 if not steps % 2 else 0
        answer.extend((width, height, initial, len(group), types.count(3)))
        answer.extend(cells)
        answer.extend(types)
    assert {p for p, t in dist.items() if t == d} <= seen
    # Faces with no candidate corner cannot score. No lower bound on edits there is needed.
    assert all(corners.isdisjoint(around(p)) for p in faces - seen)
    return " ".join(map(str, answer)) + "\n"


if __name__ == "__main__":
    for k in (7, 8, 9):
        print(k, problem(k), end="")
