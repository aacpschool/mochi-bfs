"""Verify the 4,063-cell layer, all attaining expressions and distinct point sets."""

from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
import json

from bounds import table, TARGET
from examples import (
    ROOT,
    MINIMAL,
    LARGE,
    RARE,
    TOTAL,
    FINAL,
    BOARDS,
    saved,
    frequencies,
    demo_data,
)
from geometry import library, draw, decode, combine, signature
from recipes import collect, scan, unpack
from positions import distinct, spatial
from family import verify_band


def witnesses(graph):
    seeds, signatures = library()
    join = combine(
        *[decode(v)[0] for v in seeds[-2:]], -2, -2, [decode(v)[1] for v in seeds[-2:]]
    )
    assert signature(join[0]) == (32, 20, 20, 35, 140, 2)
    print("Verified", len(signatures), "leaves. Reversed pair", signature(join[0]))
    for name, rank, target in (
        ("old", None, (118, 120, 4062)),
        ("same", None, (116, 122, 4061)),
        ("leaf38", MINIMAL, (116, 122, 4063)),
        ("leaf64", LARGE, (116, 122, 4063)),
        ("rare", RARE, (116, 122, 4063)),
    ):
        lines = (ROOT / (name + ".txt")).read_text().splitlines()
        if rank is not None:
            assert lines == unpack(graph, seeds, rank)
        state, points, key = draw(lines, modern=rank is not None)
        b, c, f = target
        assert state[:5] == (166, b, c, 255, f)
        if rank is not None:
            layer = {(0, 0)}
            remaining = points.copy()
            for _ in range(255):
                layer = {
                    (i + a, j + b)
                    for i, j in layer
                    for a in (-1, 1)
                    for b in (-1, 1)
                    if (i + a, j + b) in remaining
                }
                remaining.difference_update(layer)
            assert not remaining and len(layer) == 4063
            pair = {(9, -113), (17, -113)} if name == "rare" else {(13, -113), (13, -111)}
            assert pair <= layer
        print(name, "BFS", *state, "profile", *key)
    for rank in (0, TOTAL // 2, TOTAL - 1):
        state, _, _ = draw(unpack(graph, seeds, rank))
        assert state[:5] == (166, 116, 122, 255, 4063)
    html = (ROOT / "braid.html").read_text(encoding="utf-8")
    blob = html.split('<script id="data" type="application/json">')[1].split("</script>")[0]
    assert json.loads(blob) == demo_data()
    return signatures


def check_nodes(graph):
    nodes, roots = graph
    weights, total, first, sizes = scan(*graph)
    assert len(nodes) == 260 and sum(len(q) for s, q in nodes) == 1133
    assert total == TOTAL and len(weights) == 1004
    assert {k[0] for k in weights} == set(range(38, 65))
    assert {k[1] for k in weights} == set(range(2, 19))
    assert {k[2] for k in weights} == {2, 3, 4}
    assert all(k[2] == k[3] and k[4] == 6 for k in weights)
    assert first[38, 2, 2, 2, 6] == MINIMAL and first[64, 18, 4, 4, 6] == LARGE
    assert weights[38, 2, 2, 2, 6] == 113374080
    rows = [" ".join(map(str, (*k, weights[k]))) for k in sorted(weights)]
    assert rows == (ROOT / "parts.txt").read_text().splitlines()
    print("Optimal states", len(nodes), "expressions", total, "profiles", len(weights))
    paths = []
    for i, (stamp, ways) in enumerate(nodes):
        out = Counter()
        for choice in ways:
            if len(choice) == 1:
                out[()] += 1
                continue
            a, b, l, r = choice
            assert 0 <= a < i and 0 <= b < i
            left, right = nodes[a][0], nodes[b][0]
            if left[1] + 2 < right[1]:
                assert left == [20, 12, 18, 23, 68, 4] and nodes[a][1] == [[4371]]
                assert right == [20, 16, 16, 21, 72, 8] and nodes[b][1] == [[4372]]
                assert stamp == [32, 20, 20, 35, 140, 2] and l == r == -2
                out[("",)] += 1
            else:
                for L, n in paths[a].items():
                    for R, m in paths[b].items():
                        key = tuple("L" + p for p in L) + tuple("R" + p for p in R)
                        out[key] += n * m
        assert sum(out.values()) == sizes[i]
        paths.append(out)
    counts = sum((paths[k] for k in roots), Counter())
    assert len(counts) == 4
    assert set.intersection(*map(set, counts)) == {"RLRLR", "RRLLR"}
    assert set.union(*map(set, counts)) == {"RLRLR", "RRLLR", "LRRLR", "RLLRR"}
    for key, n in sorted(counts.items()):
        print("Locations", *key, n)
    assert {tuple(nodes[k][0][:-1]) for k in roots} == {(166, 116, 122, 255, 4063)}
    assert {nodes[k][0][-1] for k in roots} == {0, 8, 16, 24}
    for k in roots:
        for a, b, l, r in nodes[k][1]:
            assert nodes[a][0][:5] == [116, 82, 82, 173, 1969]
            assert nodes[b][0][:5] == [122, 82, 84, 175, 2094]
            assert l == r == -2


def rare_cases(graph):
    # Every expression switches exactly one pair of final sites for the other.
    jobs, _, _, _, _ = spatial(graph, True)
    four = [(9, -113), (17, -113), (13, -113), (13, -111)]
    masks = {}
    for key, choices in jobs.items():
        possible = set()
        for core, children in choices:
            s = {sum(1 << i for i, v in enumerate(four) if v in core)}
            for k in children:
                s = {a | b for a in s for b in masks[k]}
            possible.update(s)
        masks[key] = possible
    assert masks[None] == {3, 12}
    data = frequencies()
    assert len(data) == 4820 and sum(v == FINAL for v in data.values()) == 3319
    small = min(data.values())
    assert {p for p, v in data.items() if v == small} == set(four[:2])
    assert {p for p, v in data.items() if v == FINAL - small} == set(four[2:])
    assert Fraction(small, FINAL) == Fraction(216, 333787)
    print("Rarest sites", *four[:2], "frequency", Fraction(small, FINAL))


def full(seeds, graph):
    old, coarse, detail = table(seeds[:-2], 9200, False)
    assert old[TARGET] == 4062 and coarse[TARGET] < 4062
    assert {(b, d) for (b, d, h), v in detail[TARGET].items() if v == 4062} == {
        (118, 253),
        (118, 255),
        (118, 257),
    }

    def pair_cap():
        k = (33, 21)
        return max(
            [coarse.get(k, 0)]
            + [v for (b, d, h), v in detail[k].items() if b == 20 and d == 35]
        )

    assert pair_cap() == 139
    old, coarse, detail = None, None, None
    best, coarse, detail = table(seeds, 7200, True, 65536)
    assert best[TARGET] == 4063 and coarse[TARGET] < 4063
    assert pair_cap() == 140
    assert collect(seeds, best, coarse, detail) == graph
    n, freq, turns = distinct(graph, True)
    assert (n, freq) == (FINAL, frequencies())
    assert turns == {
        ("LRRLR", (104, -84, 0, -1, -1, 0)),
        ("RLLRR", (20, 34, 0, -1, -1, 0)),
        ("RLRLR", (62, 90, 0, 1, 1, 0)),
        ("RRLLR", (104, 32, 0, -1, -1, 0)),
    }
    n, freq, other = distinct(graph, False)
    assert (n, len(freq), sum(v == n for v in freq.values())) == (BOARDS, 15137, 10680)
    assert turns == other
    verify_band(best)


def main():
    arg = ArgumentParser(description=__doc__)
    arg.add_argument(
        "--examples", action="store_true", help="use the stored optimum graph and frequencies"
    )
    args = arg.parse_args()
    graph = saved()
    data = witnesses(graph)
    check_nodes(graph)
    rare_cases(graph)
    if args.examples:
        print("Stored data checked. Bounds and distinct sets were not recomputed.")
    else:
        full(data, graph)
        print("All checks passed.")


if __name__ == "__main__":
    main()
