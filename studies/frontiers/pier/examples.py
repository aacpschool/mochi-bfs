"""Construct the example boards and check their layer scores."""

from itertools import product
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from frame38 import ROOTS, ROWS, bfs, diagram, measure, old_sites, pack

# Distances, with the starting vertex at distance 0.
FORK = {
    (20, -2): 28,
    (21, -1): 29,
    (20, 0): 30,
    (19, 1): 31,
    (18, 0): 32,
    (17, 1): 33,
    (16, 2): 34,
    (22, 0): 30,
    (23, -1): 31,
    (24, 0): 32,
}
REVERSE = {
    (16, 2): 26,
    (17, 1): 27,
    (18, 0): 28,
    (20, 0): 30,
    (21, -1): 31,
    (22, 0): 32,
}
# Last three angles on the middle line, in the order shown in the demo.
ENDS = [(3, 0, 1), (3, 2, 0), (3, 2, 1), (0, 0, 0), (0, 1, 0), (2, 0, 0), (2, 1, 0)]
ARMS = [None, (14, -4), (14, -6)]


def sample(tail, arm):
    assert 0 <= tail < 7 and 0 <= arm < 3
    text = (
        ROOT.parents[1] / "ford" / ("high.txt" if tail < 3 else "back.txt")
    ).read_text()
    p = {
        v
        for row, line in zip(ROWS, text.splitlines())
        for v, c in zip(row, line)
        if c == "#"
    }
    assert diagram(p) == text
    # Toggle just the cells that differ from the two examples of 094.
    if tail in (1, 2):
        p ^= {(26, 0), (28, 2), (29, 3)}
        if tail == 1:
            p ^= {(28, 0), (28, -2)}
    if tail == 3:
        p ^= {(26, -2), (26, 0), (26, 2)}
    if tail in (5, 6):
        p ^= {(22, 4), (24, 0), (24, 2), (24, 4), (26, 2), (26, 4), (27, 5)}
        if tail == 5:
            p ^= {(26, -2), (26, 0)}
    if arm:
        p.remove(ARMS[arm])
    return p


def check_examples():
    data = []
    previous = None
    ends = [set(), set()]
    checks = 0
    for tail, arm in product(range(7), range(3)):
        rev = int(tail >= 3)
        p = sample(tail, arm)
        a = bfs(p)
        path = REVERSE if rev else FORK
        assert all(v in a[t] for v, t in path.items())
        if rev:
            assert {(19, -1), (19, 1)} & a[29]
        m, e, d, old = measure(p)
        assert (m, e, d, len(old)) == (
            69,
            101 + 2 * rev + int(arm > 0),
            5 - int(arm > 0),
            25 - 2 * rev,
        )
        assert (
            len([v for v in old if v[1] < 0]),
            len([v for v in a[37] - old if v[1] < 0]),
        ) == (14 - rev, 32 + rev)
        assert a[20] - ROOTS == {(12, 6), (14, -6), (14, -4)} - {ARMS[arm]}
        for v, k in zip(((24, 0), (26, 0), (28, 0)), ENDS[tail]):
            assert v in a[38 - 2 * k] if k else v not in p
        seam = {v for v in a[37] if abs(v[1]) == 1}
        last = 29 - 2 * rev
        assert seam == {(last, -1), (last, 1)} | ({(27, 1)} if not tail else set())
        if arm:
            assert a[37] == previous
        else:
            previous = a[37]
        ends[rev].add(frozenset(previous))
        for loss in range(len(old) + 1):
            smaller = p - set(sorted(old)[:loss])
            assert measure(smaller)[:3] == (69, e + loss, d)
            checks += 1
        data.append(pack(p))
    assert len(set(data)) == 21 and checks == 522
    for group, want in zip(ends, ({(27, 1), (29, 3)}, {(25, 3), (27, 5)})):
        assert len(group) == 2
        x, y = group
        assert x ^ y == want
    print(
        "Checked 21 boards, four example terminal sets and 522 choices of retained old count."
    )
    return {
        "boards": data,
        "old": sorted(map(list, old_sites())),
        "paths": [[[*v, t] for v, t in d.items()] for d in (FORK, REVERSE)],
        "ends": list(map(list, ENDS)),
    }
