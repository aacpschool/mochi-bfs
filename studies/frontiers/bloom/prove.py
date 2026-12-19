"""Regenerate each exclusion proof with Glucose and validate it before releasing it."""

import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from boards import HERE, tiles
from side import excluded


def build(folder, source):
    exe = folder / source
    subprocess.run(
        ["c++", "-O3", "-std=c++17", HERE / (source + ".cpp"), "-o", exe], check=True
    )
    return exe


def verify_side(job):
    from pysat.solvers import Solver

    exe, key = job
    formula = excluded(key, tiles()[key])
    with TemporaryDirectory() as tmp:
        cnf, trace = Path(tmp) / "input", Path(tmp) / "proof"
        with cnf.open("w") as out:
            print(formula.n, len(formula.clauses), file=out)
            for c in formula.clauses:
                print(*c, 0, file=out)
        with Solver(
            name="glucose42", bootstrap_with=formula.clauses, with_proof=True
        ) as s:
            assert s.solve() is False, key
            with trace.open("w") as out:
                for row in s.get_proof():
                    print(row, file=out)
        result = subprocess.check_output([exe, cnf, trace], text=True)
        assert result == "verified\n"
        return key, len(formula.clauses)


def check_checker(folder, exe):
    """A valid derivation, a non-consequence, and a truncated trace."""
    inp, proof = folder / "test", folder / "result"
    for data, lines, accept in [
        ("2 4\n1 2 0\n1 -2 0\n-1 2 0\n-1 -2 0\n", "1 0\n0\n", True),
        ("2 2\n1 2 0\n-1 -2 0\n", "1 0\n0\n", False),
        ("2 4\n1 2 0\n1 -2 0\n-1 2 0\n-1 -2 0\n", "0\n", False),
    ]:
        inp.write_text(data)
        proof.write_text(lines)
        p = subprocess.run([exe, inp, proof], capture_output=True, check=False)
        assert (p.returncode == 0) == accept


def prove(jobs):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        exe = build(folder, "rup")
        check_checker(folder, exe)
        tasks = [(exe, key) for key in sorted(tiles())]
        with ProcessPoolExecutor(jobs) as pool:
            for case, n in pool.map(verify_side, tasks):
                print("RUP", *case, n, flush=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("Use a positive job count")
    prove(args.jobs)
