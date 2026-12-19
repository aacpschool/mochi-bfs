"""Check the short suffix of the path when the middle line is blocked."""

from collections import Counter
from itertools import product

from frame38 import EARLY, FACES, TRUNK, near


def suffixes():
    # Read a monotone path to (16,-2) backwards. The first six steps
    # give its suffix from distance 10. Allow an arbitrary earlier prefix.
    for delta in product((-1, 1), repeat=6):
        path = [(16, -2)]
        for dj in delta:
            i, j = path[-1]
            path.append((i - 1, j + dj))
        # The right branch requires (13,1) at 15 and (12,0) at >=14.
        minimum = {(13, 1): 15, (12, 0): 14, **{z: 18 for z in TRUNK - EARLY}}
        if any(
            i < minimum.get((i, j), 0)
            or any(i + 1 < minimum.get(q, 0) for q in near((i, j)))
            for i, j in path
        ):
            continue
        yield path


def validate(task):
    counts = Counter()
    for path in suffixes():
        even = set(path[::2])
        odd = set(path[1::2])
        blocked = set().union(*(near(v) for v in even | TRUNK))
        early = even | set().union(*(near(v) for v in odd))
        mode = "B" if path[-1] == (10, -6) else "A"
        assert path[-1] in {(10, -6), (10, -4), (10, -2)}
        counts[mode] += 1
        hidden = {(10, -2), (10, -4), (12, -2), (12, -4), (14, -2)}
        absent = {(11, -3), (13, -3)}
        if mode == "B":
            hidden |= {(10, -6), (14, -4)}
            absent |= {(9, -5), (11, -5), (13, -5)}
        else:
            absent.add((9, -3))
        assert absent <= blocked
        for q in hidden - early:
            assert q != (14, -4) and len((near(q) & FACES) - blocked) < 2
        # Test the actual masks and face classes sent to the C++ scan.
        for c in range(3):

            def parse(m, c=c):
                rows = task(8, False, c, m).splitlines()
                n = int(rows[0].split()[2])
                corners = dict(
                    zip(product(range(1, 15), range(1, 10)), map(int, rows[1].split()))
                )
                kinds = {
                    (x, y): t
                    for x, y, t in (map(int, s.split()) for s in rows[3 + n :])
                }
                return rows[2 : 2 + n], corners, kinds

            area, base, types = parse("normal")
            other, mask, actual = parse(mode)
            for i, j in hidden:
                base[i // 2, -j // 2] = 1
            for i, j in absent:
                types[(i + 1) // 2, (1 - j) // 2] = 2
            assert area == other and mask == base and actual == types
    return counts
