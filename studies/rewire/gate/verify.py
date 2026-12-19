"""Verify component counts, optimal sensors and moves on all four board families."""

import json
from collections import Counter
from itertools import combinations, pairwise
from math import prod

from classes import HERE, MOVES, Analysis, encode, label
from decode import unpack
from model import frame, last_layers
from walk import check, crossings, route, shortest

# Pairwise disjoint changes across different components. The first four
# are all witnessed at M=67. Any fixed universal observation set must hit each.
TESTS = [
    ((5, -1), (7, -1)),
    ((7, 1), (9, 1)),
    ((9, -1), (11, 1)),
    ((10, -2), (11, -1)),
    ((11, 11), (14, 14)),
    ((11, 9), (9, 11), (13, 13)),
]


def connected(n, edges):
    seen = {0}
    for _ in range(n):
        for i, j in edges:
            if i in seen or j in seen:
                seen.update((i, j))
    return len(seen) == n


def audit(z, u):
    cc = z.components(u)
    n = len(cc)
    extras = crossings(z, u)
    spectrum = {}
    for i, j in combinations(range(n), 2):
        dist, masks = z.differences(cc[i], cc[j])
        assert 2 <= dist <= 3 and all(delta.bit_count() == dist for delta in masks)
        spectrum[i, j] = set(masks)
    threshold = max(next(iter(ms)).bit_count() for ms in spectrum.values())
    # In each of these factors the same lower bound holds across *all* pairs.
    assert all(next(iter(ms)).bit_count() == threshold for ms in spectrum.values())
    for i in range(1, n):
        jumps = shortest(extras, 0, i)
        assert all((p ^ q).bit_count() == threshold for p, q in jumps)
    # Find all single templates at minimum distance which alone can join the pieces.
    templates = {
        d
        for ms in spectrum.values()
        for d in ms
        if connected(n, [pair for pair, row in spectrum.items() if d in row])
    }
    return threshold, spectrum, templates


def example(z, fixed, pieces, choice):
    p = fixed
    for u, c in zip(pieces, choice):
        p |= z.example(z.components(u)[c])
    return p


def census(all_paths):
    a = Analysis()
    z = a.z
    targets = last_layers()
    rows = ["M layer rule components min_batch class:count"]
    proof = []
    report = []
    tests = {encode(r): i for i, r in enumerate(TESTS)}
    assert sum(x.bit_count() for x in tests) == len(set().union(*map(set, TESTS)))
    evidence = {}
    examples = []
    audits = {}
    for m, seq in sorted(a.book.groups.items()):
        counts, types, width = Counter(), Counter(), Counter()
        possible = None
        for k, root in enumerate(seq, 1):
            test, groups = a.classify(root)
            fixed, pieces = a.decompose(root)
            n = prod(len(z.components(u)) for u in pieces)
            assert n == len(groups)
            counts[n] += 1
            types[test or "-"] += 1
            threshold = 1
            last = targets[m][k - 1]
            for u in pieces:
                cc = z.components(u)
                if len(cc) == 1:
                    continue
                if u not in audits:
                    audits[u] = audit(z, u)
                cost, pairs, one = audits[u]
                threshold = max(cost, threshold)
                if m >= 67:
                    assert cost == 2
                    possible = one if possible is None else possible & one
                    if m == 67 and k in (7, 109):
                        report.append(
                            f"67 {k} single-template options "
                            + str([sorted(unpack(p)) for p in sorted(one)])
                        )
                for (i, j), edits in pairs.items():
                    for delta in edits & tests.keys():
                        h = tests[delta]
                        if h in evidence or m != (67 if h < 4 else 64):
                            continue
                        x = z.bridge(cc[i], cc[j], delta)
                        assert x is not None
                        for v in pieces:
                            if u != v:
                                x |= z.example(v)
                        x |= fixed
                        y = x ^ delta
                        assert label(test, x) != label(test, y)
                        check([x], last)
                        check([y], last)
                        evidence[h] = (m, k, x, y)
            width[threshold] += 1
            assert threshold == (3 if "R" in test else 2 if test else 1)
            rows.append(
                f"{m} {k} {test or '-'} {n} {threshold} "
                + " ".join(f"{tag}:{count}" for tag, count in groups.items())
            )
            show = (m, k) in [
                (67, 7),
                (67, 73),
                (67, 109),
                (64, 117),
                (64, 169),
                (68, 13),
                (69, 30),
            ]
            if all_paths or show:
                start = example(z, fixed, pieces, [0] * len(pieces))
                end = example(
                    z, fixed, pieces, [len(z.components(u)) - 1 for u in pieces]
                )
                if start == end:
                    sizes = a.book.sizes(m, k)
                    start = encode(a.book.select(m, k, min(sizes))[1])
                    end = encode(a.book.select(m, k, max(sizes), sizes[max(sizes)])[1])
                path = route(a, root, start, end)
                check(path, last)
                if show:
                    examples.append(
                        [
                            m,
                            k,
                            test,
                            {tag: str(n) for tag, n in groups.items()},
                            frame.pack(unpack(start)),
                            [sorted(unpack(x ^ y)) for x, y in pairwise(path)],
                        ]
                    )
                for x, y in pairwise(path):
                    assert (label(test, x) != label(test, y)) == (
                        (x ^ y).bit_count() > 1
                    )
                assert max((p ^ q).bit_count() for p, q in pairwise(path)) == threshold
        assert m != 67 or not possible
        report.append(
            f"{m} components {dict(sorted(counts.items()))} total {sum(k * n for k, n in counts.items())}"
        )
        report.append(
            f"{m} rules {dict(sorted(types.items()))} batch {dict(sorted(width.items()))}"
        )
    assert len(evidence) == 6
    for i in sorted(evidence):
        m, k, x, y = evidence[i]
        proof.append(f"{m} {k} {frame.pack(unpack(x))} {frame.pack(unpack(y))}")
        report.append(f"sensor {i + 1} {m} {k} {sorted(unpack(x ^ y))}")
    assert len(audits) == 14 and len(MOVES) == 4
    examples.sort(key=lambda row: (row[0] != 67, row[0], row[1]))
    return {"components.txt": rows, "pairs.txt": proof, "report.txt": report}, examples


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--paths", action="store_true", help="solve and replay a path for every layer"
    )
    parser.add_argument("--write", action="store_true", help="update all three tables")
    args = parser.parse_args()
    data, examples = census(args.paths)
    page = HERE / "gate.html"
    html = page.read_text()
    (old,) = [s for s in html.splitlines() if s.startswith("const paths = ")]
    new = "const paths = " + json.dumps(examples, separators=(",", ":")) + ";"
    if args.write:
        page.write_text(html.replace(old, new))
    else:
        assert old == new
    for name, lines in data.items():
        path = HERE / name
        text = "\n".join(lines) + "\n"
        if args.write:
            path.write_text(text)
        else:
            assert text == path.read_text(), name
    print("\n".join(data["report.txt"]))
