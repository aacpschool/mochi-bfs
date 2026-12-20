"""Check witnesses, the geometry, the integer hull, and optionally every upper bound."""

import shutil
import sys
from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

import many
from examples import ROOT, measure, records, select
from geometry import geometry
from search import compile_tools, join, right, side_table

TAGS = ("XR", "ZR", "YG")


def hull(best):
    # Maintain the strictly concave envelope. Points on the same
    # straight segment need not be kept as separate vertices.
    corners = []

    def cost(i, j):
        return Fraction(best[i] - best[j], j - i)

    for i in range(len(best)):
        while len(corners) > 1 and cost(corners[-2], corners[-1]) >= cost(
            corners[-1], i
        ):
            corners.pop()
        corners.append(i)
    lines = []
    for i, j in pairwise(corners):
        slope = cost(i, j)
        a, b = slope.numerator, slope.denominator
        c = a * i + b * best[i]
        lines.append((a, b, c))
        equal = [m for m, v in enumerate(best) if a * m + b * v == c]
        print(f"{a} M + {b} O <= {c}   equality at M =", *equal)
    assert len(lines) == 10
    for m, v in enumerate(best):
        assert v == min((c - a * m) // b for a, b, c in lines)
    assert sum(best) + len(best) - 1 == 6259
    print("Every nonzero lattice point occurs. Total pairs:", sum(best) + len(best) - 1)


def lower(all_pairs):
    data = records()
    out = []
    checks = 0
    for m, (cap, p) in enumerate(data):
        for o in range(int(m == 0), cap + 1) if all_pairs else (cap,):
            q = select(m, o, data)
            assert q <= p
            count, _, _, old = measure(q)
            assert count == m and len(old) == o
            checks += 1
        out.append(cap)
    print("Original four-neighbour BFS checked", checks, "boards.")
    return out


def saved():
    lines = (ROOT / "bounds.txt").read_text().splitlines()
    assert lines[0] == "M XR ZR YG"
    answers = {k: [] for k in TAGS}
    for m, line in enumerate(lines[1:]):
        i, *values = map(int, line.split())
        assert i == m and len(values) == 3
        for k, v in zip(TAGS, values):
            if v >= 0:
                assert m == len(answers[k])
                answers[k].append(v)
            else:
                assert v == -1
    for v in answers.values():
        assert v == sorted(v, reverse=True)
    return answers


def recompute(folder, args):
    if sys.byteorder != "little":
        raise RuntimeError("Use a little-endian machine for the saved fingerprints")
    compile_tools(folder, args.full)
    if args.full:
        for name in "XYZ":
            side_table(folder, name, args.jobs)
        right(folder, args.jobs)
    else:
        for name in "XYZRG":
            shutil.copyfile(args.tables / name, folder / name)
    fingerprints = dict(
        row.split() for row in (ROOT / "tables.txt").read_text().splitlines()
    )
    for name in "XYZRG":
        table = folder / name
        assert sha256(table.read_bytes()).hexdigest() == fingerprints[name], name
    if args.save:
        args.save.mkdir()
        for name in "XYZRG":
            shutil.copyfile(folder / name, args.save / name)
    return {k: join(folder, *k) for k in TAGS}


def main():
    parser = ArgumentParser(description=__doc__)
    g = parser.add_mutually_exclusive_group()
    g.add_argument(
        "--full", action="store_true", help="Rebuild all five half tables from scratch"
    )
    g.add_argument(
        "--tables", type=Path, help="Repeat the three joins on tables saved by --full"
    )
    parser.add_argument(
        "--save", type=Path, help="Save the five tables in a new directory with --full"
    )
    parser.add_argument("--jobs", type=int, default=1, help="Lower search concurrency")
    parser.add_argument(
        "--all", action="store_true", help="Run a BFS for each attainable score pair"
    )
    args = parser.parse_args()
    if args.jobs < 1 or (args.save and (not args.full or args.save.exists())):
        parser.error("Use positive --jobs and a new --save folder with --full")
    best = lower(args.all)
    geometry()
    reports = saved()
    if args.full or args.tables:
        with TemporaryDirectory() as work:
            actual = recompute(Path(work), args)
        assert reports == actual
        print(
            "Verified search and joins." if args.full else "Rejoined five saved tables."
        )
    else:
        print("Using the three stored upper bounds. Run --full to regenerate them.")
    ceiling = [
        max(v[i] if i < len(v) else -1 for v in reports.values())
        for i in range(max(map(len, reports.values())))
    ]
    assert ceiling == best and all(a > b for a, b in pairwise(best))
    print("All 70 old-site maxima match the upper bounds.")
    hull(best)
    many.check(best)


if __name__ == "__main__":
    main()
