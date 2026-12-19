"""Verify both finite barriers and all the opening counts."""

import argparse
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from random import Random

import center
import demo
from dial import draw, parse
from history import Book, reach
from ring import HERE, START, near


def physical(b, k):
    p = b.lookup(k)
    prefix = b.prefix(k)
    cells = b.board(k)
    assert b.rank(cells) == k
    dist = reach(b.c, cells)
    assert cells == parse(b.c, draw(b.c, cells))
    assert all(dist[q] == r for q, r in p.times.items())
    assert all(dist[q] == p.faces[q] for q in prefix & p.faces.keys())
    assert all(dist[q] == r + p.d for q, r in b.tail.items())
    score = sum(r == p.d for r in dist.values())
    assert score == (272 if b.c == 30 else 281)
    assert {q for q, r in dist.items() if r == p.d - 17} == b.ring.P


def proof(b):
    ring = b.ring
    print(
        "ring",
        b.c,
        len(ring.T),
        len(ring.B),
        len(ring.N),
        len(ring.optional),
        ring.connected,
    )
    R = {(20, -14), (26, -14), (26, 14), (16, b.c - 16)}
    S = {(22, -14), (24, -14), (24, 14), (18, b.c - 16)}
    totals = Counter()
    sizes = Counter()
    for p in b.plans:
        D = p.times
        assert {q for q, r in D.items() if r == p.d - 19} == R
        assert {q for q, r in D.items() if r == p.d - 21} == S
        # A vertex at cut needs a predecessor. Every eligible predecessor
        # is surrounded by known early angles, ports, and forbidden angles.
        last = {f for f, r in p.faces.items() if r == p.d - 18}
        assert len(last) == 8 and all(
            (near(f) & ring.angles) - D.keys() <= ring.N for f in last
        )
        assert all(len(near(f) & ring.P) == 1 for f in last)
        assert all(len(near(v) & last) == 2 for v in ring.P)
        top = set(D) | p.faces.keys() | {(1, -1)}
        before = reach(b.c, top)
        assert before == D | p.faces | {(0, 0): 0, (1, -1): 1}
        # Verify every local mask, independently of the decomposition.
        for q, r in D.items():
            if q == START:
                continue
            roots = {f for f in near(q) if p.faces.get(f) == r - 1}
            assert any(
                all(
                    any(v in roots and m >> j & 1 for j, v in enumerate(keys))
                    for m in masks
                )
                for keys, masks in p.blocks
            )
        totals[p.d, bool(p.missing)] += p.size
        sizes += p.distribution()
    assert sum(totals.values()) == sum(sizes.values()) == b.size
    print(
        "schedules",
        len(b.plans),
        "centers",
        len(b.order),
        "unit",
        b.unit,
        "prefixes",
        b.size,
    )
    for d, x in sorted(totals):
        print(
            "time",
            d,
            "missing",
            int(x),
            "schedules",
            sum(p.d == d and bool(p.missing) == x for p in b.plans),
            "prefixes",
            totals[d, x],
        )
    print(
        "sizes",
        min(sizes),
        max(sizes),
        *(sizes[k] for k in range(min(sizes), max(sizes) + 1)),
    )
    center.check(b)
    rng = Random(148)
    checks = {0, b.size - 1}
    for j in range(len(b.plans)):
        groups = [n for n, key in enumerate(b.order) if b.which[key] == j]
        checks.update([groups[0] * b.unit, (groups[-1] + 1) * b.unit - 1])
        checks.add(rng.choice(groups) * b.unit + rng.randrange(b.unit))
    for k in sorted(checks):
        physical(b, k)
    print("round trips", len(checks))


def direct(b):
    # Independently run BFS on every possible central mask. Keep all exterior
    # choices identical. Bit x*64+y+30 represents cell (x,y).
    def bit(v):
        x, y = v
        assert 0 < y + 30 < 63
        return 1 << (x * 64 + y + 30)

    def encode(cells):
        return sum(map(bit, cells))

    source = bit((0, 0))
    fixed = encode(b.prefix(0) - set(b.keys)) | source
    goal = encode(b.ring.P)
    steps = [bit(p) for p in b.keys]
    count = 0
    active = fixed
    # Gray order changes just one bit of the board.
    for i in range(1 << len(b.keys)):
        if i:
            active ^= steps[(i & -i).bit_length() - 1]
        key = i ^ (i >> 1)
        layer = source
        unused = active ^ source
        t = 0
        while layer and not layer & goal:
            layer = (
                (layer << 63) | (layer << 65) | (layer >> 63) | (layer >> 65)
            ) & unused
            unused ^= layer
            t += 1
        ok = not unused and layer == goal
        assert ok == (key in b.which)
        if ok:
            assert b.plans[b.which[key]].d == t + 17
            count += 1
    assert count == len(b.order)
    print("direct", b.c, 1 << len(b.keys), count, flush=True)
    for j in range(len(b.order)):
        physical(b, j * b.unit + j % b.unit)
    print("completed boards", b.c, len(b.order), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--direct",
        action="store_true",
        help="also run 2^18 direct tests and check every center with a full continuation",
    )
    parser.add_argument(
        "--ash",
        action="store_true",
        help="look up the openings of the 222 boards of ash",
    )
    args = parser.parse_args()
    books = {c: Book(c) for c in (30, 32)}
    demo.check(books)
    output = StringIO()
    with redirect_stdout(output):
        for b in books.values():
            proof(b)
    report = output.getvalue()
    print(report, end="", flush=True)
    assert report == (HERE / "checks.txt").read_text()
    if args.direct:
        for b in books.values():
            direct(b)
    if args.ash:
        import cross

        cross.verify(books)


if __name__ == "__main__":
    main()
