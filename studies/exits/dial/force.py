"""Check that ports equality forces the ring, using the 12 goals already tested in spur."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from ring import HERE, rows

sys.path.insert(0, str(HERE.parent / "ports"))
from problem import domains, encode, problem
from run import build, scan

sys.path.insert(0, str(HERE.parent / "spur"))
from switches import geometry


def test(c):
    marks, _ = rows(c)
    previous, _ = geometry(c)
    # Keep the extra faces monitored in the original search as well.
    extras = {30: {(17, 17), (21, -17), (21, 17)}, 32: {(19, 19), (21, -17)}}[c]
    more = (marks - previous) | extras
    assert len(more) == (24 if c == 30 else 25)
    assert marks <= previous | more
    codes = {((x + 1) // 2, (y + 31) // 2): 2 for x, y in more}
    dom, faces = domains(c, 15)
    _, seq, args = problem(c, 15)
    return encode(20, (c + 30) // 2 - 1, 9, dom, faces, codes), seq, args


def verify(cases):
    expected = {
        30: (272, 235, 0, 549, 14, 1684659117, 69664444),
        32: (281, 242, 0, 571, 15, 3539704396, 202722298),
    }
    with TemporaryDirectory() as tmp:
        exe = build(Path(tmp))
        for c in cases:
            answer, stats, _ = scan(exe, *test(c), 26)
            assert (*answer, *stats) == expected[c]
            print("forced", c, *answer, *stats, flush=True)


if __name__ == "__main__":
    verify(list(map(int, sys.argv[1:])) or (30, 32))
