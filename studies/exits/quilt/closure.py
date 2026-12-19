"""Check the distance formula and closure under bounded, score-preserving exchanges."""

import argparse
import os
import subprocess
import sys
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory

from layers import HERE, bounds, claim, group
from zones import names

# layers adds the other parts of this article. Reuse the CNF primitives from A.
sys.path.insert(0, str(HERE.parent / "ash"))
from grid import near, ports
from model import Formula

if not __debug__:
    raise RuntimeError("Enable assertions")

CAP, PERIOD = 11, 6
LIMIT = CAP + PERIOD - 1
RADIUS = 5


def choices(c, core, union):
    # Different times or dead ends can encode the same position set.
    table = {names(key): z for key, z in claim().items() if key[0] == c}
    axes = []
    for i, column in enumerate(zip(*table)):
        bank = defaultdict(list)
        for name, z in zip(column, table.values()):
            bank[name.split("/")[0] if i == 0 else name].append(z)
        options = {frozenset.intersection(*rows) - core for rows in bank.values()}
        assert len({len(x) for x in options}) == 1
        if any(options):
            axes.append(sorted(options, key=sorted))
    assert sum(len(set().union(*axis)) for axis in axes) == len(union - core)
    assert {core.union(*row) for row in product(*axes)} == group(c)
    return axes


def check_graph(c):
    n = 272 if c == 30 else 281
    core, _ = bounds(c)
    assert len(core) == (257 if c == 30 else 262)
    assert sum(i == 41 for i, j in core) > RADIUS
    # Two double switches and two four-target switches. All others are single.
    bits = {}
    pair = (2, 4) if c == 30 else (3, 4)  # c,e or d,e (zero-based)
    for (frame, code, left, _), z in claim().items():
        if frame != c:
            continue
        word = code.removesuffix("T")
        double = tuple(word[i] for i in pair)
        single = tuple(x for i, x in enumerate(word) if i not in pair)
        values = (left, code.endswith("T"), *double, *single)
        previous = bits.setdefault(z, values)
        assert previous == values
    size = len(bits)
    assert size == len(set(bits.values())) == (56 if c == 30 else 240)
    assert all(len(z) == n for z in bits)
    cost = [[len(s - t) for t in bits] for s in bits]
    limit = max(map(max, cost))
    assert limit == (15 if c == 30 else 19)
    codes = list(bits.values())
    # Packets of sizes 4,4,2 do not fit in two steps of size five.
    exceptions = set()
    minimum = {}
    for i, j in combinations(range(size), 2):
        a, b = codes[i], codes[j]
        diff = [x != y for x, y in zip(a, b)]
        q, p, r = sum(diff[:2]), sum(diff[2:4]), sum(diff[4:])
        assert cost[i][j] == 4 * q + 2 * p + r
        minimum[i, j] = 4 if q else 2 if p else 1
        if (q, p, r) == (2, 1, 0):
            exceptions.add((i, j))
    assert len(exceptions) == (24 if c == 30 else 208)
    print("exceptional pairs", c, len(exceptions))

    # Require equality in the triangle inequality at every step. Such a
    # route attains its target without moving any switch twice.
    for step in range(1, limit + 1):
        adj = [[j for j, x in enumerate(row) if 0 < x <= step] for row in cost]
        sizes, distances = Counter(), Counter()
        for i, row in enumerate(cost):
            dist = {i: 0}
            queue = [i]
            for u in queue:
                for j in adj[u]:
                    if j not in dist and row[j] == row[u] + cost[u][j]:
                        dist[j] = dist[u] + 1
                        queue.append(j)
                if len(dist) == size:
                    break
            for j in range(i + 1, size):
                if minimum[i, j] > step:
                    assert j not in dist
                else:
                    r = (row[j] + step - 1) // step
                    assert dist[j] == r + (step == 5 and (i, j) in exceptions)
            sizes[len(dist)] += 1
            distances.update(dist.values())
        parts = sorted(x for x, count in sizes.items() for _ in range(count // x))
        if step in (2, 3):
            assert parts == ([7, 7, 21, 21] if c == 30 else [60] * 4)
        elif step >= 4:
            assert parts == [size]
        if step in (4, 5):
            diameter = max(distances)
            stats = distances[1] // 2, diameter, distances[diameter] // 2
            if step == 4:
                assert stats == ((384, 4, 84) if c == 30 else (3720, 5, 192))
            else:
                assert stats == ((534, 3, 252) if c == 30 else (5736, 4, 552))
            print("edges, diameter, farthest pairs", c, step, *stats)
    print("distance formula", c, size * (size - 1) // 2, "pairs, limits 1 to", limit)


def ring(c):
    rows = (HERE.parent / "dial/ring.txt").read_text().splitlines()
    (row,) = [r for r in rows if r.startswith(f"{c} marks ")]
    return {tuple(map(int, p.split(","))) for p in row.split()[2:]}


def require_exchange(f, score, core, union, axes, n, k):
    # Select a reference set Z from the product. Require at least n-k
    # targets in Z and at least k outside. Flags need only forward implications.
    old = [v for p, v in score.items() if p in core]
    extra = [v for p, v in score.items() if p not in union]
    f.at_least(old, len(core) - k)
    hit = old.copy()
    for axis in axes:
        ids = [f.var() for _ in axis]
        f.choice(ids)
        for cells in zip(*map(sorted, axis), strict=True):
            u = f.var()
            hit.append(u)
            for v, p in zip(ids, cells):
                if p in score:
                    f.add(-u, -v, score[p])
                else:
                    f.add(-u, -v)
        for p in sorted(frozenset.union(*axis) & score.keys()):
            x = f.var()
            f.add(-x, score[p])
            for v, z in zip(ids, axis):
                if p in z:
                    f.add(-x, -v)
            extra.append(x)
    f.at_least(hit, n - k)
    f.at_least(extra, k)


def create(c, k, *, block=True):
    n = 272 if c == 30 else 281
    core, union = bounds(c)
    axes = choices(c, core, union)
    f = Formula()
    roots = {}
    for h in range(-28, c, 2):
        lost = sum(
            (i == 1 and j <= h + 2) or (i == 3 and abs(j - h) == 1) for i, j in core
        )
        if lost <= k:
            roots[h] = f.var()
    f.choice(list(roots.values()))
    # 0 = wall. Keep 1..10 exact, then cycle through 11..16.
    z = {
        (i, j): [f.var() for _ in range(LIMIT + 1)]
        for i in range(2, 42, 2)
        for j in range(-28, c, 2)
    }
    for (i, j), opts in z.items():
        f.choice(opts)
        if i != 2:
            continue
        for h, root in roots.items():
            if h == j:
                f.add(-root, *opts[CAP:])
                for var in opts[:CAP]:
                    f.add(-root, -var)
            elif j <= h + 2:
                f.add(-root, opts[0])

    score = {}
    up, down = defaultdict(list), defaultdict(list)
    for i in range(1, 42, 2):
        for j in range(-29, c, 2):
            if i == 1 and all(j <= h + 2 for h in roots):
                continue
            corners = sorted(near((i, j)) & z.keys())
            for a, b in [(t, t - 1) for t in range(1, LIMIT + 1)] + [(CAP, LIMIT)]:
                if b and len(corners) < 2:
                    continue
                v = f.var()
                if i == 1:
                    for h, root in roots.items():
                        if j <= h + 2:
                            f.add(-root, -v)
                f.add(-v, *(z[p][a] for p in corners))
                if b:
                    f.add(-v, *(z[p][b] for p in corners))
                else:
                    score[i, j] = v
                for p in corners:
                    opts = z[p]
                    if b:
                        f.add(-v, opts[a], opts[b], opts[0])
                        up[p, b].append(v)
                    else:
                        f.add(-v, opts[1], opts[0])
                        for var in opts[2:]:
                            f.add(-v, -var)
                    # p is the only high corner of this outgoing face.
                    q = f.var()
                    f.add(-q, v)
                    f.add(-q, opts[a])
                    for r in corners:
                        if r != p:
                            f.add(-q, -z[r][a])
                    down[p, a].append(q)
    for (i, j), opts in z.items():
        for t, x in enumerate(opts[1:], 1):
            f.add(-x, *down[(i, j), t])
            root = [roots[j]] if i == 2 and j in roots else []
            f.add(-x, *up[(i, j), t], *root)

    # A board satisfying all three conditions already belongs to E.
    marks = ring(c)
    assert 0 in roots and marks <= score.keys()
    if block:
        f.add(
            -roots[0],
            *(-score[p] for p in sorted(marks)),
            *(-z[p][9] for p in sorted(ports(c))),
        )
    if k == 0:
        # Core lemma: no score threshold and no reference set.
        for p in sorted(core):
            f.add(score[p])
    else:
        require_exchange(f, score, core, union, axes, n, k)
    return f, score, z, roots


def write_cnf(f, path):
    with path.open("w") as out:
        print(f.n, len(f.clauses), file=out)
        for row in f.clauses:
            print(*row, 0, file=out)


def admit(c):
    """Remove only the final exclusion and test every known (time, layer) pair."""
    from pysat.solvers import Cadical195

    f, score, z, roots = create(c, RADIUS, block=False)
    count = 0
    with Cadical195(bootstrap_with=f.clauses) as s:
        for (frame, word, moved, d), targets in claim().items():
            if c != frame:
                continue
            assert targets <= score.keys() and ring(c) <= targets
            source = CAP + (d // 2 - CAP) % PERIOD
            force = [roots[0], z[2, 0][source], *(z[p][9] for p in ports(c))]
            force.extend(x if p in targets else -x for p, x in score.items())
            assert s.solve(assumptions=force), (frame, word, moved, d)
            count += 1
    assert count == (56 if c == 30 else 360)
    print("admitted", c, count, flush=True)


def refute(c, k, folder, exe):
    import pysolvers
    from pysat.solvers import Cadical195

    f, *_ = create(c, k)
    cnf = folder / "instance"
    write_cnf(f, cnf)
    with Cadical195(bootstrap_with=f.clauses, with_proof=True) as solver:
        assert solver.solve() is False
        # Stream the binary trace directly. get_proof() expands all lines
        # into a Python list and can use several GiB on these instances.
        pysolvers.flushpr(solver.prfp)
        solver.prfile.seek(0)
        subprocess.run([exe, cnf, "--binary"], stdin=solver.prfile, check=True)
    print("RUP", c, k, f.n, len(f.clauses), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prove", action="store_true", help="rebuild and check every refutation"
    )
    parser.add_argument(
        "--core", action="store_true", help="rebuild just the two core refutations"
    )
    parser.add_argument("--frame", type=int, choices=(30, 32))
    args = parser.parse_args()
    frames = [args.frame] if args.frame else [30, 32]
    for c in frames:
        check_graph(c)
        admit(c)
    if args.prove or args.core:
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            exe = folder / "rup"
            src = HERE.parents[1] / "frontiers/bloom/rup.cpp"
            subprocess.run(
                [os.environ.get("CXX", "c++"), "-std=c++17", "-O3", src, "-o", exe],
                check=True,
            )
            for c in frames:
                for k in range(RADIUS + 1 if args.prove else 1):
                    refute(c, k, folder, exe)
