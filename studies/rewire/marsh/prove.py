"""Replay the mist merge, the half covers and every surviving pair of layers."""

import argparse
import hashlib
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

from reservoir import DIST, HERE, halves, layers, shortlist

# isort: split
from decode import unpack
from model import bits, domains, rules
from moves import edits
from side import Formula
from strips import excluded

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
        row.split()
        for row in (HERE.parent.parent / "frontiers/mist" / "tables.txt").read_text().splitlines()
    )
    for name in "XYZRG":
        assert hashlib.sha256((tables / name).read_bytes()).hexdigest() == hashes[name]
    # Keep all rows reaching 31, including dominated scores with the same labels.
    source = (BLOOM / "cuts.cpp").read_text()
    for before, after in [
        ("low = 27, high = 34", "low = 24, high = 43"),
        ("firstRight = 30, lastRight = 37", "firstRight = 24, lastRight = 43"),
        ("argc == 3", "argc == 4"),
        ("!(r.k & 63)", "bool(r.k & 63) != (argv[3][0] == 'X')"),
        ("if (o < 0)", "if (i + j != 67)"),
        ("if (a + b + gain == o)", "if (a + b + gain >= 31)"),
        ("i, j, a, b);", "i, j, 31 - b - gain, b);"),
        ("r.a[i] - 1 + gain != best", "r.a[i] - 1 + gain < best"),
    ]:
        assert source.count(before) == 1
        source = source.replace(before, after)
    path = folder / "recover.cpp"
    path.write_text(source)
    exe = build(path, folder / "recover")
    out = []
    for mode in ("XR", "ZR", "YG"):
        lines = subprocess.check_output(
            [exe, tables / mode[0], tables / mode[1], mode], text=True
        ).splitlines()
        print("cuts", mode, len(lines), flush=True)
        out.extend(mode + " " + s for s in lines)
    assert out == (HERE / "cuts.txt").read_text().splitlines()


@lru_cache(50)
def domain(i):
    return domains(unpack(layers()[i - 1][0]))


def joint(i, j):
    """Physical boards at distance <= d, excluding every displayed directed edit."""
    tag, h = shortlist()[i, j]
    f = Formula()
    one = f.new()
    f.add(one)
    walls = []
    for v in (i, j):
        d = domain(v)
        lookup = []
        for m in d:
            if m.bit_count() == 1:
                row = {m: one}
            else:
                row = {b: f.new() for b in bits(m)}
                f.add(*row.values())
                for x, y in combinations(row.values(), 2):
                    f.add(-x, -y)
            lookup.append(row)
        for clause in rules(d):
            f.add(*(lookup[p][b] for p, m in clause for b in bits(m)))
        walls.append([row.get(1, -one) for row in lookup])
    spend = []
    cost = 0
    for x, y in zip(*walls):
        if x == y:
            continue
        if x == -y:
            cost += 1
            continue
        if abs(x) == 1 or abs(y) == 1:
            spend.append(-x * y)
        else:
            p = f.new()
            f.add(-x, y, p)
            f.add(x, -y, p)
            spend.append(p)
    assert h == cost
    f.at_least([-p for p in spend], len(spend) + cost - DIST[tag])
    for close, open_ in edits()[i, j]:
        avoid = []
        for b in bits(close | open_):
            k = b.bit_length() - 1
            x, y = walls[0][k], walls[1][k]
            avoid.extend([x, -y] if close & b else [-x, y])
        f.add(*avoid)
    return f


def check(item):
    from pysat.solvers import Solver

    exe, key = item
    if len(key) == 2:
        f = joint(*key)
        cover = edits()[key]
    else:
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
    p.add_argument("--tables", type=Path, help="directory with X,Y,Z,R,G of mist")
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--only", choices=["moves", "halves"])
    args = p.parse_args()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        if args.tables:
            recover(args.tables, folder)
        exe = build(BLOOM / "rup.cpp", folder / "rup")
        jobs = []
        if args.only != "halves":
            jobs.extend((exe, k) for k in shortlist())
        if args.only != "moves":
            jobs.extend(
                (exe, k) for k in sorted(halves(), key=lambda k: -len(halves()[k]))
            )
        with ProcessPoolExecutor(args.jobs) as pool:
            for key, n, k in pool.map(check, jobs):
                print("RUP", *key, n, k, flush=True)
        print("checked", len(jobs), flush=True)


if __name__ == "__main__":
    main()
