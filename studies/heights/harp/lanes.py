"""Exact longest induced paths on narrow grids. Plain Python, no solver."""

from argparse import ArgumentParser
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable assertions")

HERE = Path(__file__).resolve().parent


def data():
    paths = {}
    rules = {}
    for row in (HERE / "paths.txt").read_text().splitlines():
        fields = row.split()
        if fields[0] == "end":
            h, n, edges, cut, p, g, w0 = map(int, fields[1:])
            rules[h] = p, g, w0, cut, n, edges
        else:
            h, w, a, i, *cols = map(int, fields)
            assert len(cols) == w and (h, w) not in paths
            paths[h, w] = a, i, cols
    return paths, rules


PATHS, RULES = data()


def recipe(h, w):
    assert h in RULES and w >= 1
    p, g, w0, *_ = RULES[h]
    k = max(0, (w - w0) // p)
    n, i, cols = PATHS[h, w - k * p]
    return n + k * g, i, p, k, cols


def latest(h, w):
    return recipe(min(h, w), max(h, w))[0]


def columns(h, w):
    _, i, p, k, cols = recipe(h, w)
    if k:
        assert i and i + p < len(cols)
        return cols[:i] + cols[i : i + p] * k + cols[i:]
    return cols


def endpoint(h, cols, n):
    """Independently walk the induced graph. Input is a list of column masks."""
    assert all(0 < v < 1 << h for v in cols)
    cells = {(x, y) for x, c in enumerate(cols) for y in range(h) if c >> y & 1}
    assert len(cells) == n
    if n == 1:
        return (0, 0)

    def adj(p):
        x, y = p
        return cells.intersection(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))

    a, b = sorted(p for p in cells if len(adj(p)) == 1)
    prev = None
    z = a
    for j in range(n - 1):
        t = adj(z)
        if prev is not None:
            t.remove(prev)
        (nxt,) = t
        prev, z = z, nxt
    assert z == b
    return a


def rows(h, w):
    a, b = sorted((h, w))
    cols = columns(a, b)
    x0, y0 = endpoint(a, cols, latest(a, b))
    if h > w:
        x0, y0 = y0, x0
    for y in range(h):
        yield "".join(
            "S"
            if (x, y) == (x0, y0)
            else "#"
            if (cols[x] >> y if h <= w else cols[y] >> x) & 1
            else "."
            for x in range(w)
        )


def period(h):
    """Smallest eventual step in counts, and first width where it holds forever."""
    p, g, w0, *_ = RULES[h]
    n = lambda w: recipe(h, w)[0]
    for q in range(1, p + 1):
        if q * g % p:
            continue
        gain = q * g // p
        bad = [w for w in range(1, w0 + p) if n(w + q) - n(w) != gain]
        if not bad or max(bad) < w0:
            return q, gain, max(bad, default=0) + 1
    raise AssertionError(h)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("height", type=int)
    p.add_argument("width", type=int)
    p.add_argument("--count", action="store_true")
    args = p.parse_args()
    h, w = args.height, args.width
    if min(h, w) not in RULES:
        p.error(f"Require 1 <= min(H,W) <= {max(RULES)}")
    if args.count:
        print(latest(h, w))
    else:
        print(h, w)
        for row in rows(h, w):
            print(row)
