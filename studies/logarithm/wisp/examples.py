"""Assign distance and extra open cells around the same corner construction."""

import sys
from argparse import ArgumentParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "studies/passage/reserve")]

from stop import draw

# isort: split
from family import build

from studies.heights.frost.plant import assemble, dump, latest

if not __debug__:
    raise RuntimeError("Enable assertions")

# H, span, integer slope, cutoff (zero = continue to full depth).
CASES = [
    (33, 600, 18, 256),
    (33, 1200, 13, 256),
    (35, 1800, 18, 256),
    (33, 2400, 18, 256),
    (33, 2400, 11, 0),
]


def corner(case):
    h, s, m, cutoff = CASES[case]
    if cutoff:
        grid, d, targets, _ = draw(h, s, m, cutoff)
    else:
        grid, goals = build(h, s, m)
        d = s
        targets = [(x, y) for x, y, _ in goals]
    rows = ["".join("#" if v else "." for v in row) for row in grid]
    return ("r", d, len(targets), rows), targets


def instance(case, mode):
    h, s, _, _ = CASES[case]
    q = s + 1
    w = 5 * q
    n = latest(h, w)
    d_min = 2 * q
    d_max = n - 1 - 2 * q * h
    assert d_min < d_max
    d, b = {
        "early": (d_min, h * w),
        "late": (d_max, h * w),
        "extra": ((d_min + d_max) // 2, 2 * q * h),
    }[mode]
    k = n - 1 - d
    assert min(h * d, k, b) == 2 * q * h
    assert (h * d == 2 * q * h, k == 2 * q * h, b == 2 * q * h) == tuple(
        mode == z for z in ("early", "late", "extra")
    )
    spec, targets = corner(case)
    dist, length = assemble(h, w, spec, k)
    assert length == d - spec[1] >= 0
    assert {v for v, t in dist.items() if t == d} == {(s - x, y) for x, y in targets}
    assert len(dist) - 1 - d <= q * h <= b
    return h, w, d, k, b, dist


def check():
    print("case H W X early-D middle-D late-D excess score")
    for i in range(len(CASES)):
        outcomes = []
        fixed = set()
        for mode in ("early", "extra", "late"):
            h, w, d, _k, _b, dist = instance(i, mode)
            outcomes.append(d)
            fixed.add((len(dist) - d - 1, sum(t == d for t in dist.values())))
            del dist
        assert len(fixed) == 1
        print(i, h, w, 2 * (CASES[i][1] + 1), *outcomes, *fixed.pop())


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("case", type=int, choices=range(len(CASES)))
    p.add_argument("mode", choices=("early", "late", "extra"))
    args = p.parse_args()
    h, w, d, _k, _b, dist = instance(args.case, args.mode)
    print(
        d + 1,
        "round,",
        sum(v == d for v in dist.values()),
        "targets,",
        len(dist) - 1 - d,
        "extra cells",
        file=sys.stderr,
    )
    print(dump(h, w, dist))


if __name__ == "__main__":
    main()
