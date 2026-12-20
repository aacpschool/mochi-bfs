"""Generate the fixed-source scans from the three physical boards."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ports"))
from boards import decode, reach
from problem import board, near, ports


def instances():
    out = {}
    for row in (HERE / "boards.txt").read_text().splitlines():
        name, c, d, bits = row.split()
        name, c, d = map(int, (name, c, d))
        assert name not in out
        cells = decode(c, bits)
        dist = reach(c, cells)
        assert max(dist.values()) == d
        cut = d - 19
        assert {q for q, t in dist.items() if t == cut} == roots(c)
        assert {q for q, t in dist.items() if t == cut + 2} == ports(c, 15)
        f = sum(t == d for t in dist.values())
        n = sum(t > cut and t % 2 == 0 for t in dist.values())
        assert (f, n) == ((272, 235) if c == 30 else (281, 242))
        out[name] = (c, d, {q: t for q, t in dist.items() if t <= cut})
    assert {k: v[:2] for k, v in out.items()} == {1: (30, 55), 3: (32, 53), 7: (32, 55)}
    return out


def roots(c):
    return {(16, c - 16), (20, -14), (26, -14), (26, 14)}


def domains(c, d, earlier):
    cut = d - 19
    start = roots(c)
    cells = board(c) - earlier.keys()
    first = {
        q
        for p in start
        for q in near(p) & cells
        if not any(earlier.get(v, cut) < cut for v in near(q))
    }
    # This includes even a dead end at cut+2, not just parents of future goals.
    second = {
        q for p in first for q in near(p) & cells if not (near(q) & earlier.keys())
    }
    live = {
        q
        for q in cells
        if all(t >= cut for t in (earlier.get(v, cut) for v in near(q)))
    }
    possible = [start]
    for _ in range(19):
        possible.append({v for p in possible[-1] for v in near(p) & live})
    assert possible[1] == first and possible[2] == second
    for k in range(18, 0, -1):
        possible[k] = {p for p in possible[k] if near(p) & possible[k + 1]}
    # No candidate for the monitored layer was lost.
    assert possible[2] == second and ports(c, 15) <= second
    dom = {}
    for step in range(2, 19, 2):
        for q in possible[step]:
            dom[q] = dom.get(q, 1) | (1 << (10 - step // 2))
    faces = {q for a in dom for q in near(a) & live}
    return dom, faces, second


def vectors(w, h, sources, labels, faces, watch, k):
    # Corner and face grids have different origins. All coordinates here
    # are already indices on those two grids.
    a = [w, h, k, len(labels)]
    for y in range(h + 2):
        for x in range(w + 2):
            a.append(-k if (x, y) in sources else labels.get((x, y), 1))
    a.extend(int((x, y) in faces) for y in range(1, h + 2) for x in range(1, w + 2))
    a.append(len(watch))
    for (x, y), t in sorted(watch.items()):
        assert (x, y) in labels and labels[x, y] & (1 << abs(t))
        a.extend((x, y, t))
    return " ".join(map(str, a)) + "\n"


def prepare_scan(c, dom, faces, second, order_file):
    def angle(q):
        i, j = q
        return (i // 2, (j + 30) // 2)

    F = {((i + 1) // 2, (j + 31) // 2) for i, j in faces}
    order = [
        tuple(map(int, row.split()))
        for row in order_file.read_text().splitlines()
    ]
    assert set(order) == F and len(F) == len(order)
    wanted = ports(c, 15)
    M = {angle(q): (9 if q in wanted else -9) for q in second}
    data = vectors(
        20,
        (30 + c) // 2 - 1,
        {angle(q) for q in roots(c)},
        {angle(q): x for q, x in dom.items()},
        F,
        M,
        10,
    )
    return data, order


def problem(c, dom, faces, second):
    data, order = prepare_scan(c, dom, faces, second, HERE / f"order{c}.txt")
    intervals = {
        30: [68, 104, 3, 157, 186, 3, 296, 311, 3, 356, 391, 3, 451, 480, 3],
        32: [
            68,
            104,
            3,
            157,
            186,
            3,
            289,
            296,
            3,
            297,
            312,
            3,
            358,
            406,
            3,
            463,
            492,
            3,
        ],
    }[c]
    return data, order, intervals
