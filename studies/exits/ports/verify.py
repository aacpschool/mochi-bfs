"""Verify the physical boards and replay the optional-source upper bounds."""

import argparse
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import boards
from compare import check as tables
from problem import HERE
from run import build, large, small

if not __debug__:
    raise RuntimeError("Do not use -O")


BASIS = (1, 2, 3, 4, 6, 7, 8, 12, 14, 15)
SUMS = {5: (1, 4), 9: (1, 8), 10: (2, 8), 11: (3, 8), 13: (1, 12)}


def read():
    rows = {}
    for line in (HERE / "counts.txt").read_text().splitlines():
        row = tuple(map(int, line.split()))
        assert len(row) == 8 and row[:2] not in rows
        rows[row[:2]] = row
    assert set(rows) == set(product((30, 32), BASIS))
    return rows


def compare(scores):
    for c in (30, 32):
        f = [0] + [scores[c, m][0] for m in range(1, 16)]
        n = [0] + [scores[c, m][1] for m in range(1, 16)]
        assert f[15] == (272 if c == 30 else 281)
        assert n[15] == (235 if c == 30 else 242)
        for x in range(1, 16):
            for y in range(1, 16):
                if x & y:
                    continue
                assert max(f[x], f[y]) < f[x | y] <= f[x] + f[y]
                if f[x | y] == f[x] + f[y]:
                    assert n[x | y] >= n[x] + n[y]
        print(
            "frame",
            c,
            "best",
            f[15],
            "corners",
            n[15],
            "exclusive",
            *(f[15] - f[15 ^ s] for s in (1, 2, 4, 8)),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ash", action="store_true", help="also check the physical boards of ash"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--all", action="store_true", help="run the 20 scans for all 30 outcomes"
    )
    group.add_argument("--quick", action="store_true", help="skip large scans")
    group.add_argument("--case", nargs=2, metavar=("C", "MASK"), type=int)
    args = parser.parse_args()
    rows = read()
    scores = {k: row[2:4] for k, row in rows.items()}
    for c in (30, 32):
        for m, (a, b) in SUMS.items():
            assert not (a & b) and m == a | b
            scores[c, m] = tuple(x + y for x, y in zip(scores[c, a], scores[c, b]))
    boards.check(scores)
    tables(scores)
    compare(scores)
    if args.ash:
        boards.cross(scores)
    if args.case and tuple(args.case) not in scores:
        parser.error("expected C=30 or 32 and MASK=1..15")
    with TemporaryDirectory() as tmp:
        exe = build(Path(tmp))
        small(exe)
        if args.quick:
            return
        selected = (
            sorted(rows)
            if args.all
            else [(args.case[0], q) for q in SUMS.get(args.case[1], (args.case[1],))]
            if args.case
            else [(30, 15), (32, 15)]
        )
        for key in selected:
            row, _ = large(exe, *key)
            assert row == rows[key], (row, rows[key])
            print("verified", *row, flush=True)


if __name__ == "__main__":
    main()
