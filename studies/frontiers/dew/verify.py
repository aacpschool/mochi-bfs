"""Verify exact paths, compare with small grids, or rebuild the proof."""

import argparse
import os
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from boards import HERE, maps, validate


def quick(show):
    count = Counter()
    examples = {}
    seen = set()
    for info, labels in maps():
        w, h, b, k = info
        assert (w, h, b) == (10, 14, 6)
        key = (k, frozenset(labels.items()))
        assert key not in seen
        seen.add(key)
        board, goals = validate(info, labels)
        assert len(goals) == 64
        examples.setdefault(goals, board)
        count[2 * k + 1, goals] += 1
    assert list(count.values()) == [108, 432, 432, 48, 96, 864, 192]
    a, b, c, d0, e, f, g = examples
    assert len(frozenset.intersection(*examples)) == 55
    assert len(frozenset.union(*examples)) == 73
    assert [len(t - u) for t, u in zip((a, c, b, f, g, e), (c, b, f, g, e, d0))] == [
        1,
        1,
        1,
        4,
        1,
        1,
    ]
    for i, ((d, _), n) in enumerate(count.items()):
        print(f"{'ABCDEFG'[i]}  D={d}  F=64  maps={n}")
    print(f"{len(seen):,} distinct maps, {len(count)} terminal sets OK")

    if show:
        goals = list(examples)["ABCDEFG".index(show)]
        board = examples[goals]
        print(f"\n{show}  S=(0,0)  B=12 C=16")
        for x in range(1, 20):
            print(
                "".join(
                    "O" if (x, y) in goals else "#" if (x, y) in board else "."
                    for y in range(-10 - (x % 2), 16, 2)
                )
            )


def compare(run, indices):
    expected = {}
    for block in (HERE / "report.txt").read_text().split("frame ")[1:]:
        b = int(block.split()[2])
        assert b not in expected
        expected[b] = "frame " + block
    assert sorted(expected) == list(range(14))
    for b in indices:
        report, source = run(10, 14, b, 64)
        assert report == expected[b], report
        if b:
            assert source.read_bytes() == (
                (HERE / "levels.txt").read_bytes() if b == 6 else b""
            )
        print(report, end="", flush=True)


def main():
    if not __debug__:
        raise RuntimeError("run without -O")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tiny", action="store_true")
    sel = ap.add_mutually_exclusive_group()
    sel.add_argument("--full", action="store_true")
    sel.add_argument(
        "--one", type=int, choices=range(14), help="b=B/2, or 0 for the even pass"
    )
    ap.add_argument("--show", choices="ABCDEFG")
    args = ap.parse_args()
    quick(args.show)
    if not (args.tiny or args.full or args.one is not None):
        return
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "verify"
        subprocess.run(
            [
                os.getenv("CXX", "c++"),
                "-std=c++17",
                "-O3",
                HERE / "verify.cpp",
                "-o",
                exe,
            ],
            check=True,
        )

        def run(w, h, b, goal):
            path = Path(tmp) / "exact.txt"
            report = subprocess.check_output(
                [exe, *map(str, [w, h, b, goal]), path], text=True
            )
            return report, path

        if args.tiny:
            from tiny import check

            check(run)
        if args.full or args.one is not None:
            compare(run, range(14) if args.full else [args.one])


if __name__ == "__main__":
    main()
