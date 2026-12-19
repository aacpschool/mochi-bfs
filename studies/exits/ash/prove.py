"""Recompute the path domains, regenerate each refutation and check it by RUP."""

import argparse
import subprocess
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from model import Formula, entries, exclusion, routes
from verify import HERE, MOVES, family, report


def validate(exe, f):
    from pysat.solvers import Solver

    with TemporaryDirectory() as tmp:
        cnf = Path(tmp) / "problem"
        proof = Path(tmp) / "proof"
        with cnf.open("w") as out:
            print(f.n, len(f.clauses), file=out)
            for clause in f.clauses:
                print(*clause, 0, file=out)
        with Solver(name="glucose42", bootstrap_with=f.clauses, with_proof=True) as s:
            assert s.solve() is False
            with proof.open("w") as out:
                for row in s.get_proof():
                    print(row, file=out)
        assert subprocess.check_output([exe, cnf, proof], text=True) == "verified\n"


def sanity():
    from pysat.solvers import Solver

    for size in range(1, 10):
        for k in range(size + 1):
            f = Formula()
            xs = [f.var() for _ in range(size)]
            f.at_least(xs, k)
            with Solver(name="glucose42", bootstrap_with=f.clauses) as s:
                for bits in product((0, 1), repeat=size):
                    forced = [v if b else -v for b, v in zip(bits, xs)]
                    assert s.solve(assumptions=forced) == (sum(bits) >= k)
        f = Formula()
        xs = [f.var() for _ in range(size)]
        f.choice(xs)
        with Solver(name="glucose42", bootstrap_with=f.clauses) as s:
            for bits in product((0, 1), repeat=size):
                forced = [v if b else -v for b, v in zip(bits, xs)]
                assert s.solve(assumptions=forced) == (sum(bits) == 1)


def admit(n, d, data):
    from pysat.solvers import Solver

    f, score, _ = exclusion(n, 0, d, data, 0, block=False)
    with Solver(name="glucose42", bootstrap_with=f.clauses) as s:
        for (_, t), targets in family(n)[2].items():
            if d == t:
                assert targets <= score.keys()
                assert s.solve(
                    assumptions=[v if p in targets else -v for p, v in score.items()]
                )


def refute(n, log, lo, hi, exe):
    summary = []
    for h, d, data in entries(n, log, lo, hi):
        if h == 0 and any(t == d for x, t in family(n)[2]):
            admit(n, d, data)
        covered = []
        for loss in range(4):
            case = exclusion(n, h, d, data, loss)
            if case is None:
                continue
            f, _, _ = case
            validate(exe, f)
            covered.append(str(loss))
        summary.append((n, h, d, "".join(covered) or "-"))
    return summary


def run(job):
    n, lo, hi, search, rup = job
    log = routes(n, search, lo, hi)
    counts = [
        int(row.split()[4]) for row in log.splitlines() if row.startswith("entry ")
    ]
    return n, lo, hi, sum(counts), refute(n, log, lo, hi, rup)


def build(folder, path):
    exe = Path(folder) / path.stem
    subprocess.run(["c++", "-O3", "-std=c++17", path, "-o", exe], check=True)
    return exe


def prove(jobs):
    sanity()
    report()
    with TemporaryDirectory() as tmp:
        search = build(tmp, HERE / "routes.cpp")
        rup = build(tmp, HERE.parent.parent / "frontiers/bloom" / "rup.cpp")
        tasks = [
            (n, lo, hi, search, rup)
            for lo, hi in [(0, 0), (-28, -2), (2, 30)]
            for n in MOVES
        ]
        with ProcessPoolExecutor(jobs) as pool:
            groups = list(pool.map(run, tasks))
        seen = {
            (n, d) for _, _, _, _, items in groups for n, h, d, _ in items if h == 0
        }
        assert {(n, d) for n in MOVES for x, d in family(n)[2]} <= seen
        total = 0
        for n, lo, hi, count, items in sorted(groups, reverse=True):
            print(n, "shifts", lo, hi, "prefixes", count)
            for _, h, d, losses in items:
                print("RUP", n, h, d, losses)
                if losses != "-":
                    total += len(losses)
        print("checked", total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    if args.jobs <= 0:
        parser.error("Choose a positive worker count.")
    prove(args.jobs)
