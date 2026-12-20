"""Build the solver, check it on small grids, then repeat the 569-face calculation."""

import argparse
import os
import subprocess
import tempfile
from pathlib import Path

from problem import HERE, problem
from tiny import cases

INTERVALS = [
    (71, 95, 3),
    (164, 182, 2),
    (229, 242, 2),
    (293, 311, 2),
    (357, 386, 3),
    (466, 485, 2),
]


def solve(exe, raw, order, bits, splits=()):
    path = exe.with_name("order.txt")
    path.write_text("".join(f"{x} {y}\n" for x, y in order))
    args = [exe, path, str(bits)] + [str(v) for triple in splits for v in triple]
    out = subprocess.run(
        args, input=raw, stdout=subprocess.PIPE, text=True, check=True
    ).stdout
    line, result, *rows = out.splitlines()
    assert line.startswith(f"faces {len(order)} width ")
    assert len(rows) == len(order)
    counts = []
    for i, row in enumerate(rows):
        j, c = map(int, row.split())
        assert j == i and c > 0
        counts.append(c)
    assert counts[-1] == 1
    _, f, _, kept, _, work, _, peak = result.split()
    assert int(work) == sum(counts) and int(peak) == max(counts)
    return (int(f), int(kept)), out


def main(quick):
    base = [
        tuple(map(int, row.split()))
        for row in (HERE / "order.txt").read_text().splitlines()
    ]
    raw, all_faces = problem()
    assert len(all_faces) == 569 and sorted(all_faces) == sorted(base)
    assert raw.startswith("1 20 30 0 511 280 ")
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "frontier"
        subprocess.run(
            [
                os.environ.get("CXX", "c++"),
                "-std=c++17",
                "-O3",
                HERE / "frontier.cpp",
                "-o",
                exe,
            ],
            check=True,
        )
        volume = 0
        for i, (data, faces, opt, size) in enumerate(cases(), 1):
            for seq in (faces, faces[::-1]):
                ans, _ = solve(exe, data, seq, 16)
                assert opt == ans
            volume += size
        print("small grids", i, "open/closed boards", volume, flush=True)
        for steps in (8, 9):
            data, faces = problem(53 - steps)
            valid = set(faces)
            seq = [p for p in base if p in valid]
            value, report = solve(exe, data, seq, 22)
            assert value == (281, 275)
            split_value, other = solve(exe, data, seq, 22, [(30, 32, 1)])
            assert split_value == value and other == report
            print("last", steps, *report.splitlines()[:2], flush=True)
        if quick:
            print("Skipped the 17-step upper bound.")
            return
        value, report = solve(exe, raw, base, 27, INTERVALS)
        assert value == (281, 275)
        assert report == (HERE / "counts.txt").read_text()
        print("last", 17, *report.splitlines()[:2])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--quick",
        action="store_true",
        help="only cross-check the solver on smaller cases",
    )
    main(parser.parse_args().quick)
