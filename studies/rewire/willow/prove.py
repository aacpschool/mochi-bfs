"""Recover the cuts from mist and certify the side cover by 50 checked RUP proofs."""

import argparse
import hashlib
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from pool import HERE, halves

# isort: split
from side import excluded

BLOOM = HERE.parent.parent / "frontiers/bloom"


def build(p, exe):
    subprocess.run(
        [
            os.environ.get("CXX", "c++"),
            "-std=c++17",
            "-O3",
            "-I",
            str(BLOOM),
            p,
            "-o",
            exe,
        ],
        check=True,
    )
    return exe


def recover(tables, folder):
    hashes = dict(
        line.split()
        for line in (HERE.parent.parent / "frontiers/mist" / "tables.txt").read_text().splitlines()
    )
    files = [tables / r for r in "XR"]
    for p in files:
        assert hashlib.sha256(p.read_bytes()).hexdigest() == hashes[p.name]
    source = (BLOOM / "cuts.cpp").read_text()
    # Same join as bloom. Accept upper sums 32 and 33. In the reverse pass
    # keep every left row which still gives at least 32 with this right row.
    for before, after in [
        ("if (o < 0)", "if (i + j != 67)"),
        ("if (a + b + gain == o)", "if (a + b + gain >= 32)"),
        ("i, j, a, b);", "i, j, 32 - b - gain, b);"),
        ("r.a[i] - 1 + gain != best", "r.a[i] - 1 + gain < best"),
    ]:
        assert source.count(before) == 1
        source = source.replace(before, after)
    path = folder / "recover.cpp"
    path.write_text(source)
    out = subprocess.check_output([build(path, folder / "recover"), *files])
    assert out == (HERE / "cuts.txt").read_bytes()
    print("cuts", len(out.splitlines()), flush=True)


def check(item):
    from pysat.solvers import Solver

    exe, key = item
    cover = halves()[key]
    f = excluded(key, cover)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        formula = path / "source"
        proof = path / "proof"
        with formula.open("w") as out:
            print(f.n, len(f.clauses), file=out)
            for row in f.clauses:
                print(*row, 0, file=out)
        with Solver(
            name="glucose42", bootstrap_with=f.clauses, with_proof=True
        ) as solver:
            assert solver.solve() is False, key
            with proof.open("w") as out:
                for line in solver.get_proof():
                    print(line, file=out)
        assert subprocess.check_output([exe, formula, proof], text=True) == "verified\n"
        return key, len(cover), len(f.clauses)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tables", type=Path, help="directory with X and R from mist")
    p.add_argument("--jobs", type=int, default=1)
    args = p.parse_args()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        if args.tables:
            recover(args.tables, folder)
        exe = build(BLOOM / "rup.cpp", folder / "rup")
        total = 0
        jobs = [(exe, key) for key in sorted(halves())]
        with ProcessPoolExecutor(args.jobs) as pool:
            for key, n, k in pool.map(check, jobs):
                print("RUP", *key, n, k, flush=True)
                total += 1
        print("checked", total, flush=True)


if __name__ == "__main__":
    main()
