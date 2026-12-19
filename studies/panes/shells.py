"""Independent integer checks of the local weights and the area identities."""

from collections import Counter
from itertools import product
import json
from pathlib import Path
from random import Random

SRC = Path(__file__).resolve().parent
ORDER = ((1, 2), (2, 3), (2, 4), (3, 4), (4, 4))


def local(i, n, links):
    seq = [0] * 33
    if i <= 10:
        seq[3 * i : 3 * i + 3] = [(1 + (i == 0)) * n, 2 * (links - n), 2 * (4 - links)]
    return seq


def weight(seq, w):
    return sum(v * (a - b) for v, a, b in zip(w, seq, seq[1:]))


def charges(lines):
    rows = (SRC / "shift.txt").read_text().splitlines()
    assert len(rows) == 33
    w = []
    for i, row in enumerate(rows[1:]):
        j, v = map(int, row.split())
        assert j == i and 0 <= v <= 50_000_000
        w.append(v)
    html = (SRC / "ripple.html").read_text(encoding="utf-8")
    data = html.split('<script id="data" type="application/json">')[1].split("</script>")[0]
    assert json.loads(data) == w
    peak = 0
    for i in range(11):
        row = [weight(local(i, *p), w) for p in ORDER]
        assert min(row) >= -50_000_000 and max(row) <= 15_000_000
        assert " ".join(map(str, ("radius", i, "charges", *row))) in lines
        peak = max(peak, max(row))
    assert weight(local(11, 4, 4), w) == 0
    return int(rows[0]), peak


def direct(pts):
    # F(a,b) counts the union of translates of the given rectangle.
    seq = []
    square = set(pts)
    even = 0
    for i in range(11):
        f = len(square)
        horizontal = square | {(x + 1, y) for x, y in square}
        vertical = square | {(x, y + 1) for x, y in square}
        doubled_mean = len(horizontal) + len(vertical)
        square = horizontal | {(x, y + 1) for x, y in horizontal}
        seq.extend(
            [2 * f if not i else f - even, doubled_mean - 2 * f, 2 * len(square) - doubled_mean]
        )
        even = len(square)
        square |= {(x + 1, y) for x, y in square}
        square |= {(x, y + 1) for x, y in square}
    return seq


def counted(pts):
    # Expand by unit steps in the king grid. Faces beyond distance 10
    # have no contribution, including the cap at 11.
    dist = dict.fromkeys(pts, 0)
    front = set(pts)
    for i in range(1, 11):
        front = {
            (x + dx, y + dy) for x, y in front for dx, dy in product((-1, 0, 1), repeat=2)
        } - dist.keys()
        dist.update(dict.fromkeys(front, i))
    faces = {(x + dx, y + dy) for x, y in dist for dx, dy in product((-1, 0), repeat=2)}
    hist = Counter()
    for x, y in faces:
        a = [dist.get((x + u, y + v), 11) for u, v in ((0, 0), (0, 1), (1, 1), (1, 0))]
        m = min(a)
        near = [z == m for z in a]
        links = sum(b or c for b, c in zip(near, near[1:] + near[:1]))
        key = sum(near), links
        assert key in ORDER
        hist[(m, *key)] += 1
    return [sum(n * local(*k)[j] for k, n in hist.items()) for j in range(33)]


def examples():
    rng = Random(20261219)
    for i in range(64):
        pts = {(0, 0)}
        if i == 1:
            pts.update((j, j) for j in range(12))
        elif i == 2:
            pts.update(
                (u, v) for u, v in product(range(8), repeat=2) if u in (0, 7) or v in (0, 7)
            )
        else:
            x = y = 0
            for _ in range(2 * i):
                x += rng.choice((-1, 0, 1))
                y += rng.choice((-1, 0, 1))
                pts.add((x, y))
        seq = direct(pts)
        assert [4 * v for v in seq] == counted(pts)
        assert all(
            a - b >= -(0 if j == 0 else 2 if j % 3 == 1 else 1)
            for j, (a, b) in enumerate(zip(seq, seq[1:]))
        )
    print("Area and face counts agree on 64 connected sets.")


if __name__ == "__main__":
    examples()
