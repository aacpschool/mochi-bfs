"""Check all positive witnesses. Optionally recompute the equality cuts from mist."""

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from itertools import pairwise, product
from pathlib import Path
from tempfile import TemporaryDirectory

from boards import (
    CAPS,
    HERE,
    MIST,
    all_boards,
    bfs,
    cases,
    gallery,
    groups,
    old_sites,
    pack,
    paired,
    tiles,
)
from prove import build
from side import Formula, excluded


def recount(tables):
    expected = dict(
        line.split() for line in (MIST / "tables.txt").read_text().splitlines()
    )
    files = [tables / side for side in "XR"]
    for p in files:
        assert hashlib.sha256(p.read_bytes()).hexdigest() == expected[p.name]
    with TemporaryDirectory() as tmp:
        out = subprocess.check_output([build(Path(tmp), "cuts"), *files])
    assert out == (HERE / "cuts.txt").read_bytes()


def cardinalities():
    # For these small inputs, the least extension sets exactly the implied ranks.
    for n in range(9):
        for cap in range(n + 2):
            f = Formula()
            variables = [f.new() for _ in range(n)]
            f.at_least(variables, cap)
            for vector in product((0, 1), repeat=n):
                yes = {i for i, value in enumerate(vector, 1) if value}
                reject = False
                for row in f.clauses:  # parent ranks are emitted after child ranks
                    if any((p in yes) if p > 0 else (-p not in yes) for p in row):
                        continue
                    if row and row[-1] > n:
                        yes.add(row[-1])
                    else:
                        reject = True
                assert reject == (sum(vector) < cap)


def closest(a, b):
    best, pairs = 1000, []
    for (i, s), (j, t) in product(enumerate(a), enumerate(b)):
        distance = len(t ^ s)
        if distance < best:
            best, pairs = distance, []
        if distance == best:
            pairs.append((i, j))
    return best, pairs


def census():
    cardinalities()
    bounds = [
        list(map(int, row.split()))
        for row in (MIST / "bounds.txt").read_text().splitlines()[1:]
    ]
    assert len(bounds) == 70
    assert all(max(x[1:]) > max(y[1:]) for x, y in pairwise(bounds))
    for m, o in CAPS.items():
        assert bounds[m][:2] == [m, o] and max(bounds[m][2:]) < o
    rows = cases()
    entries = tiles()
    cnfs = [len(excluded(key, data).clauses) for key, data in entries.items()]
    assert (len(rows), len(cnfs), sum(map(len, entries.values()))) == (25, 31, 196)
    report = [
        f"cuts {len(rows)} sides {len(entries)} tiles {sum(map(len, entries.values()))}",
        f"clauses {sum(cnfs)} (run prove.py for refutations)",
        "M O cuts products compatible distinct once twice P31 P35 intersection new union new",
    ]
    # Some risky tiles cannot be used with any partner.
    used = set()
    for _, _, l, r, _ in rows:
        for a, b in product(entries[l], entries[r]):
            if not (entries[l][a][0] and entries[r][b][0]):
                used.update(((l, a), (r, b)))
    unused = {(k, a) for k in entries for a in entries[k]} - used
    assert len(unused) == 10 and all(entries[k][a][0] for k, a in unused)

    route = {}
    for m, i, _, p, last in all_boards():
        d = 38 - 2 * int(rows[i - 1][3][1][0])
        assert d in (30, 34) and (16, 2) in bfs(p)[d]
        assert route.setdefault(last, d) == d
    sets = {}
    atlas = {"old": pack(old_sites()), "groups": {}}
    for m, seq in sorted(gallery().items()):
        goals = []
        counts = Counter()
        for board, cutids in seq:
            layers = bfs(board)
            last = frozenset(layers[37])
            assert (16, 2) in layers[route[last]]
            assert len(last - old_sites()) == m and len(last & old_sites()) == CAPS[m]
            counts[len(cutids)] += 1
            goals.append(last)
        assert set(counts) <= {1, 2}
        assert [pack(s) for s in goals] == sorted(set(map(pack, goals)))
        sets[m] = goals
        selected = [(l, r) for n, _, l, r, _ in rows if n == m]
        total = sum(len(entries[l]) * len(entries[r]) for l, r in selected)
        frequencies = Counter(route[s] + 1 for s in goals)
        common = frozenset.intersection(*goals)
        union = frozenset.union(*goals)
        report.append(
            " ".join(
                map(
                    str,
                    (
                        m,
                        CAPS[m],
                        len(selected),
                        total,
                        counts[1] + 2 * counts[2],
                        len(seq),
                        counts[1],
                        counts[2],
                        frequencies[31],
                        frequencies[35],
                        len(common),
                        len(common - old_sites()),
                        len(union),
                        len(union - old_sites()),
                    ),
                )
            )
        )
        atlas["groups"][m] = [pack(p) for p, ids in seq]

    links = {}
    for a, b, d in [(67, 68, 3), (68, 69, 13), (67, 69, 16)]:
        best, edges = closest(sets[a], sets[b])
        assert (
            best == d
            and len(edges)
            == len({i for i, j in edges})
            == len({j for i, j in edges})
            == 32
        )
        links[a, b] = dict(edges)
        delta = Counter(
            (
                tuple(sorted(sets[a][i] - sets[b][j])),
                tuple(sorted(sets[b][j] - sets[a][i])),
            )
            for i, j in edges
        )
        report.append(f"{a}->{b} nearest {best} pairs {len(edges)}")
        for (drop, add), k in sorted(delta.items()):
            report.append(f"{k} remove {drop} add {add}")
    assert links[68, 69] == {i: i for i in range(32)}
    assert links[67, 68] == links[67, 69]
    atlas["previous"] = [
        k for k, v in sorted(links[67, 68].items(), key=lambda t: t[1])
    ]
    for i, (board, _) in enumerate(groups()[69]):
        for x in (22, 24):
            p, q = paired(board, x)
            assert (len(p - q), len(q - p)) == (10, 5)
            assert bfs(p)[37] == sets[68][i] and bfs(q)[37] == sets[69][i]
    report.append("two 15-cell edits for each of 32 pairs")
    return "\n".join(report) + "\n", json.dumps(atlas, separators=(",", ":"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tables", type=Path, help="check X and R, then recompute cuts.txt"
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="rebuild report.txt and embed boards in bloom.html",
    )
    args = parser.parse_args()
    if args.tables:
        recount(args.tables)
    report, data = census()
    output = HERE / "report.txt"
    path = HERE / "bloom.html"
    prefix, line = "const atlas = ", "const atlas = " + data + ";"
    html = path.read_text()
    (prev,) = [s for s in html.splitlines() if s.startswith(prefix)]
    if args.write:
        path.write_text(html.replace(prev, line))
        output.write_text(report)
    else:
        assert output.read_text() == report and prev == line
    print(report, end="")


if __name__ == "__main__":
    main()
