"""Regenerate the allowed labels from 19 early points and up to four sources."""

from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent


def early(c):
    common = {
        (2, 0),
        (4, 0),
        (8, 0),
        (12, 0),
        (16, 0),
        (20, -14),
        (20, -2),
        (22, -14),
        (22, -12),
        (22, -8),
        (22, -4),
        (22, 14),
        (26, -14),
        (26, 14),
    }
    extra = {
        30: {(16, 14), (18, 14), (20, 2), (20, 6), (20, 10)},
        32: {(16, 16), (18, 16), (20, 4), (20, 8), (20, 12)},
    }
    return common | extra[c]


def ports(c, mask):
    pts = [(18, -14), (28, -14), (28, 14), (14, c - 16)]
    return {p for i, p in enumerate(pts) if mask & (1 << i)}


def near(p):
    i, j = p
    return {(i + a, j + b) for a, b in product((-1, 1), repeat=2)}


def board(c):
    return {
        (i, j)
        for i in range(1, 42)
        for j in range(-29, c)
        if (i - j) % 2 == 0 and (i > 2 or j > 2)
    }


def domains(c, mask):
    cells = board(c)
    corners = {p for p in cells if p[0] % 2 == 0}
    blocked = set().union(*(near(p) for p in early(c)))
    faces = cells - corners - blocked
    assert len(early(c)) == 19
    adj = {
        p: {v for q in near(p) & faces for v in (near(q) & corners) - {p}}
        for p in corners
    }
    dom = {p: 1 for p in corners}
    layer = ports(c, mask)
    for k in range(9, 0, -1):
        for p in layer:
            dom[p] |= 1 << k
        layer = {p for q in layer for p in adj[q]}
    vals = {(i // 2, (j + 30) // 2): v for (i, j), v in dom.items() if v > 1}
    needed = {
        ((i + 1) // 2, (j + 31) // 2)
        for i, j in faces
        if any(dom.get(p, 1) > 1 for p in near((i, j)))
    }
    return vals, needed


def encode(w, h, source, values, faces, marks=None):
    if marks is None:
        marks = {}
    assert set(marks) <= set(faces) and len(marks) < 32
    assert set(marks.values()) <= {2, 3}
    assert len(values) < 1024
    assert all(
        0 <= i <= w + 1 and 0 <= j <= h + 1 and m > 1 for (i, j), m in values.items()
    )
    assert all(1 <= i <= w + 1 and 1 <= j <= h + 1 for i, j in faces)
    numbers = [w, h, source, len(values)]
    numbers.extend(values.get((x, y), 1) for y in range(h + 2) for x in range(w + 2))
    numbers.extend(
        marks.get((x, y), int((x, y) in faces))
        for y in range(1, h + 2)
        for x in range(1, w + 2)
    )
    return " ".join(map(str, numbers)) + "\n"


def readers(c, mask):
    # Type 2 must be a target. Type 3 must be blocked by an angle above label 1.
    left, right = mask % 4, mask // 4
    marks = {}
    if left:
        marks[31, -11] = 2 if left == 1 else 3
        marks[21, -17] = 2 if left == 3 else 3
    if right:
        marks[13, c - 13] = 2 if right != 2 else 3
        marks[21, c - 9] = 2 if right == 3 else 3
    return marks


def problem(c, mask):
    order = [
        tuple(map(int, s.split()))
        for s in (HERE / f"order{c}.txt").read_text().splitlines()
    ]
    values, faces = domains(c, mask)
    assert set(order) == domains(c, 15)[1] and len(order) == len(set(order))
    seq = [p for p in order if p in faces]
    assert len(seq) == len(faces)
    # The intervals only reduce memory. Reindex them for each subset.
    plan = {
        30: [
            (71, 95, 3),
            (164, 182, 3),
            (229, 242, 2),
            (292, 310, 3),
            (356, 381, 3),
            (448, 463, 3),
        ],
        32: [
            (71, 95, 3),
            (164, 182, 3),
            (229, 242, 2),
            (294, 312, 3),
            (358, 387, 3),
            (467, 486, 3),
        ],
    }[c]
    spans = {q: [] for q in values}
    for i, (x, y) in enumerate(seq):
        for p in product((x - 1, x), (y - 1, y)):
            if p in spans:
                spans[p].append(i)
    assert all(spans.values())
    intervals = []
    for a, b, t in plan:
        group = set(order[a : b + 1])
        indices = [i for i, q in enumerate(seq) if q in group]
        if not indices:
            continue
        l, r = indices[0], indices[-1]
        available = sum(v[0] < l and v[-1] > r for v in spans.values())
        if available:
            intervals.extend((l, r, min(t, available)))
    marks = {((i + 1) // 2, (j + 31) // 2): t for (i, j), t in readers(c, mask).items()}
    return encode(20, (30 + c) // 2 - 1, 9, values, faces, marks), seq, intervals
