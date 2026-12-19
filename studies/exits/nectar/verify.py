"""Check the offline atlas, or derive all the boards anew."""

import argparse
import json
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from random import Random

import window
from book import Atlas, pack, payload, serialize
from grid import HERE, frame
from solve import build, cases, stats, validate_counts


def count_text(hist):
    for (c, word, moved, d), (profile, _, _) in sorted(hist.items()):
        print(c, word + "+" * moved, d, sum(profile), *profile)


def report(hist):
    for c in [30, 32]:
        for moved in [0, 1]:
            group = [k for k in hist if k[0] == c and k[2] == moved]
            tail = Counter()
            by_step = Counter()
            for k in group:
                profile = hist[k][0]
                tail.update(dict(enumerate(profile)))
                by_step[k[3], len(profile) - 1] += 1
            print("sets", c, moved, len(group), sorted(by_step.items()))
            for h in sorted(tail):
                print("extra", h, tail[h])
            for i, name in enumerate(["stop", "all"], 1):
                values = Counter()
                for k in group:
                    values.update(hist[k][i])
                print(name, *stats(values), sum(values.values()))


def compare(hist):
    for key, (profile, a, b) in hist.items():
        c, name, moved, d = key
        if moved:
            continue
        more, x, y = hist[c, name, 1, d]
        assert a == x and len(profile) == len(more)
        for i in range(1, len(profile)):
            assert sum(profile[: i + 1]) * 15691 == sum(more[: i + 1]) * 16717
        assert b.keys() == y.keys()
        lo = min(b)
        assert all(b[t] == y[t] if t < lo + 2 else b[t] > y[t] for t in b)


def check(name, func, *args):
    stream = StringIO()
    with redirect_stdout(stream):
        func(*args)
    assert stream.getvalue() == (HERE / name).read_text(), name
    print("matched", name, flush=True)


def sample(atlas, exhaustive):
    rng = Random(149)
    n = reflected = 0
    for key, root in atlas.roots.items():
        c, name, moved, d = key
        for h, num in enumerate(atlas.table.heights(root)):
            if exhaustive:
                tests = {0, num - 1, rng.randrange(num)}
            elif h == 0 or key[1].count("1") == 1:
                tests = {rng.randrange(num)}
            else:
                continue
            for j in sorted(tests):
                cells = atlas.sample(key, h, j)
                dist = atlas.check(key, cells)
                assert max(dist.values()) == d + h
                assert frame(c).parse(frame(c).draw(cells)) == cells
                assert atlas.locate(c, cells) == (key, h, j)
                if h == 0:
                    other = atlas.reflect(cells)
                    assert len(other) == len(cells) and atlas.reflect(other) == cells
                    assert atlas.locate(c, other)[:2] == ((c, name, 1 - moved, d), 0)
                    reflected += 1
                n += 1
    print("decoded", n, "reflections", reflected, flush=True)


def example(atlas):
    key = 32, "001000000", 0, 53
    g = frame(32)
    v = (38, -22)
    p = atlas.sample(key, 0, 0)
    q = atlas.reflect(p)
    assert v not in atlas.mirror and v in atlas.patch
    assert len(p) == 759 and v not in p
    assert atlas.locate(32, p | {v}) == (key, 1, 4174708211712)
    moved = 32, key[1], 1, 53
    a, b = atlas.check(key, p | {v}), atlas.check(moved, q)
    assert max(a.values()) == a[v] == 54 and b[37, -21] == 49
    z = g.walk(atlas.reflect(p | {v}))
    assert z[37, -21] == 49 and z[v] == 50 and z[39, -23] == 51
    assert {x for x, t in z.items() if t == 53} == atlas.targets[moved] - {(39, -23)}
    print("one more corner", len(p) + 2, "281 to 280", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--quick",
        action="store_true",
        help="skip reconstruction and check the packed counts and sample boards",
    )
    parser.add_argument(
        "--more",
        action="store_true",
        help="also test each height at both endpoint ranks and a random rank",
    )
    args = parser.parse_args()
    atlas = Atlas(json.loads(payload()))
    stored = {
        k: (atlas.table.heights(root), None, None) for k, root in atlas.roots.items()
    }
    check("counts.txt", count_text, stored)
    if not args.quick:
        log = []
        items = list(cases(log))
        print(
            "paths",
            len(log),
            sum(row[3] for row in log),
            sum(len(row) - 4 for row in log),
            len(items),
            flush=True,
        )
        nodes, roots = build(items)
        hist, groups = validate_counts(items, nodes, roots)
        assert len(nodes) == 12963 and sum(groups.values()) == 222
        compare(hist)
        check("report.txt", report, hist)
        region = window.check(items)
        check("window.txt", window.report, *region)
        assert serialize(pack(items, nodes, roots, *region[:2])) == payload()
        for case in items:
            k = case.key()
            assert case.goals == atlas.targets[k]
            assert atlas.locate(case.c, case.example)[:2] == (k, 0)
        print("nodes", len(nodes), "example boards", len(items), flush=True)
    example(atlas)
    sample(atlas, args.more)


if __name__ == "__main__":
    main()
