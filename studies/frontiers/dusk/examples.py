"""Construct the example boards and check their layer scores."""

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


def board(name):
    base = ROOT.parents[1] / "ford" if name == "high.txt" else ROOT
    text = (base / name).read_text()
    p = {
        z
        for row, line in zip(ROWS, text.splitlines())
        for z, c in zip(row, line)
        if c == "#"
    }
    assert diagram(p) == text
    return p


ENDS = [(3, 0, 1), (3, 2, 0), (3, 2, 1)]


def sample(which=1, tail=0, arm=0):
    p = board(["old.txt", "best.txt", "high.txt"][which])
    if which == 2:
        # Match the early part of best.txt without changing the score of pier.
        p ^= {(1, 5), (2, 6), (3, 5), (8, 2), (9, 1), (9, 3)}
    if tail:
        p ^= {(26, 0), (28, 2), (29, 3)}
        if tail == 1:
            p ^= {(28, 0), (28, -2)}
    if arm:
        p.remove((14, -2 - 2 * arm))
    return p


def check():
    result = []
    for which in range(3):
        for tail in range(3):
            for arm in range(3):
                p = sample(which, tail, arm)
                m, e, d, old = measure(p)
                a = bfs(p)
                s = 0 if arm == 0 else 1
                assert (m, e, d, len(old)) == [
                    (68, 94 + s, 7 - s, 30),
                    (68, 95 + s, 5 - s, 31),
                    (69, 101 + s, 5 - s, 25),
                ][which]
                assert all(v in a[t] for v, t in FORK.items())
                k = {
                    z: 19 - t // 2 for t, row in enumerate(a) if not t % 2 for z in row
                }
                assert tuple(k.get((x, 0), 0) for x in [24, 26, 28]) == ENDS[tail]
                assert sum(j < 0 for i, j in a[37] - old) == 32
                assert sum(j < 0 for i, j in old) == 14
                if which == 1:
                    assert {z for z in a[20] - ROOTS if z[1] > 0} == {(12, 6)}
                    assert all(j <= 0 or i >= 15 for i, j in p ^ sample(0, tail, arm))
                    assert a[:19] == bfs(sample(0, tail, arm))[:19]
                    assert a[:31] == bfs(sample(2, tail, arm))[:31]
                    assert (
                        len(p ^ sample(0, tail, arm)) == 28
                        and len(p ^ sample(2, tail, arm)) == 21
                    )
                result.append(pack(p))
    assert len(set(result)) == 27
    for e in range(94, 128):
        p = example(e)
        m, v, d, old = measure(p)
        assert v == e and m == 68 and len(old) == min(30 if e == 94 else 31, 127 - e)
    print("BFS: 27 distinct boards, all 34 attainable losses at M=68.")
    return {"boards": result, "old": [list(t) for t in sorted(old_sites())]}


def example(e):
    assert 94 <= e <= 127
    if e == 94:
        return sample(0)
    if e == 95:
        return sample()
    p = sample(1, 0, 1)
    return p - set(sorted(measure(p)[3])[: e - 96])


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser(
        description="Print a board with 68 new sites and the most old sites for this loss."
    )
    parser.add_argument("loss", type=int, choices=range(94, 128), metavar="94..127")
    print(diagram(example(parser.parse_args().loss)), end="")
