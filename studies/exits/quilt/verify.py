"""Rebuild the classification and the local tables, or audit their portable copy."""

import argparse
import json
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from itertools import groupby
from math import prod
from random import Random

from layers import HERE, claim, derive

# layers adds the sibling study paths before these imports.
# isort: split
from atlas import Atlas, identity, payload
from book import serialize
from circuit import CounterTable
from grid import frame
from problem import early
from solve import build, stats
from window import multiply
from zones import SIZES, all_cases, make


def positions(x):
    for c in (30, 32):
        for j, zone in enumerate(x.areas[c][:-1]):
            for i, points in groupby(sorted(zone), lambda q: q[0]):
                print(c, j, i, *(t for _, t in points))


def factors(x):
    for c in (30, 32):
        assert list(map(len, x.areas[c])) == SIZES[c]
        for j, bank in enumerate(x.banks[c]):
            for k, r in bank.items():
                vals = x.table.heights(r)
                assert all(vals) and len(vals) <= 5
                print(c, j, k, len(x.targets[c][j][k]), sum(vals), *vals)


def report(x):
    for c in (30, 32):
        for d in [55] if c == 30 else [53, 55, 0]:
            for e in [0] if c == 30 else [0, 1]:
                prev = 0
                print("frame", c, "step", d, "early", e)
                for h in range(5):
                    p = Counter({1: 1})
                    for j, bank in enumerate(x.banks[c]):
                        subtotal = Counter()
                        for name, root in bank.items():
                            if j == 0:
                                if d and int(name.split("/")[1][:2]) != d:
                                    continue
                                if e and name.endswith("-"):
                                    continue
                            if h == 0 or h == 4:
                                # A local polynomial from nectar includes a dummy origin.
                                part = x.table.polynomial(root, h)
                                subtotal.update({i - 1: n for i, n in part.items()})
                            else:
                                subtotal[0] += x.table.count(root, h)
                        p = multiply(p, subtotal)
                    n = sum(p.values())
                    print(h, n - prev, n, *(stats(p) if h in (0, 4) else ()))
                    prev = n


def check(name, func, x):
    f = StringIO()
    with redirect_stdout(f):
        func(x)
    assert f.getvalue() == (HERE / name).read_text(), name
    print("matched", name, flush=True)


def sample(x, more):
    rest = [("000000", 0, 0), ("0", 0, 0), ("0", 0, 0), ("base", 0, 0)]
    fast = x.assemble(32, [("000/53", 0, 7618738175), *rest])
    slow = x.assemble(32, [("000/55", 0, 2040733439), *rest])
    assert fast - slow == {(18, 0), (19, 3)} and slow <= fast
    rng = Random(150)
    counts = {}
    total = 0
    for c in (30, 32):
        signatures = {}
        for opt in x.options(c):
            key = identity(c, opt)
            expected = x.goals(c, opt)
            assert len(expected) == (272 if c == 30 else 281)
            assert signatures.setdefault(key, expected) == expected
            roots = [bank[name] for bank, name in zip(x.banks[c], opt)]
            a = counts.setdefault(key, Counter())
            a.update({h: prod(x.table.count(r, h) for r in roots) for h in range(5)})
            for level in range(5) if more else [0]:
                codes = []
                for name, r in zip(opt, roots):
                    h = min(level, len(x.table.heights(r)) - 1)
                    n = x.table.exact(r, h)
                    rank = (
                        [0, n - 1, rng.randrange(n)][(level + total) % 3] if more else 0
                    )
                    codes.append((name, h, rank))
                cells = x.assemble(c, codes)
                dist = frame(c).walk(cells)
                assert all(dist.get(p, key[-1]) < key[-1] - 17 for p in early(c)) == (
                    not opt[0].endswith("-")
                )
                if more or total % 19 == 0:
                    assert x.locate(c, cells) == codes
                total += 1
        assert len(signatures) == (56 if c == 30 else 360)
        assert len({frozenset(z) for z in signatures.values()}) == (
            56 if c == 30 else 240
        )
    for (c, name, moved, d), new in counts.items():
        if not name.endswith("T"):
            continue
        old = counts[c, name[:-1], moved, d]
        for h in range(5):
            num, den = (
                ((17, 12), (136584448, 162969945))
                if c == 30
                else ((49, 51), (4381, 4599))
            )[int(h > 0)]
            assert new[h] * den == old[h] * num
    print("decoded", total, "combinations", len(counts), flush=True)
    return counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--quick", action="store_true", help="use only the stored product")
    p.add_argument(
        "--more", action="store_true", help="also locate five boards per option tuple"
    )
    p.add_argument(
        "--scan", action="store_true", help="also recompute both C++ exclusions"
    )
    args = p.parse_args()
    x = Atlas(json.loads(payload()))
    check("regions.txt", positions, x)
    check("factors.txt", factors, x)
    check("report.txt", report, x)
    counts = sample(x, args.more)
    if not args.quick:
        derive()
        items = all_cases()
        assert serialize(make(items)) == payload()
        for c in (30, 32):
            for opt in x.options(c):
                assert x.goals(c, opt) == claim()[identity(c, opt)]
        # Count the entire boards once more, without using the partition.
        nodes, roots = build(items)
        table = CounterTable(nodes)
        assert roots.keys() == counts.keys()
        for key, root in roots.items():
            assert table.count(root, 4) == table.count(root, 7)
            assert all(counts[key][h] == table.count(root, h) for h in range(5))
        print("whole boards agree", len(roots), flush=True)
    if args.scan:
        from outside import verify

        verify()


if __name__ == "__main__":
    main()
