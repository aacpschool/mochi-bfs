"""Reconstruct all optimum boards, count them, and certify their edit graph."""

import argparse
import json
from itertools import combinations
from math import prod

from audit import audit
from diagram import build, distance, geodesic, irreducible, summary, union
from domains import CELLS, HERE, NAMES, anchors, bfs, check_board, factors


def clusters(dists, threshold):
    left = set(NAMES)
    out = []
    while left:
        q = [min(left)]
        seen = set(q)
        for a in q:
            for b in sorted(left - seen):
                if dists[a, b] <= threshold:
                    q.append(b)
                    seen.add(b)
        out.append("".join(sorted(seen)))
        left -= seen
    return out


def describe(samples, late):
    graphs = {}
    targets = {}
    print("mode", "peak" if late else "last")
    print("class D fixed groups width choices count min max minimal diameter")
    for name, (z, fixed) in zip(NAMES, samples):
        parts = factors(z, fixed, late)
        a = build(fixed, parts)
        graphs[name] = a
        targets[name] = z
        count, lo, hi = summary(a)
        assert count == prod(t.bit_count() for _, t in parts)
        diameter, _, p, q = distance(a, a, True)
        assert check_board(p, z, late) == check_board(q, z, late)
        geodesic(a)
        print(
            name,
            fixed[next(iter(z))],
            len(fixed),
            len(parts),
            max(len(g) for g, _ in parts),
            max(t.bit_count() for _, t in parts),
            count,
            lo,
            hi,
            irreducible(a),
            diameter,
        )
    total = sum(summary(a)[0] for a in graphs.values())
    print("total", total)
    distances = {}
    print("pair minimum number-of-closest-pairs")
    for a, b in combinations(NAMES, 2):
        score, num, p, q = distance(graphs[a], graphs[b])
        check_board(p, targets[a], late)
        check_board(q, targets[b], late)
        assert score > 0
        if a+b=="AC" and late:
            assert q-p=={(6,-8)} and not p-q
            before,after=bfs(p),bfs(q)
            assert {v:(before.get(v),after[v]) for v in q if before.get(v)!=after[v]}=={
             (6,-8):(None,18), (5,-9):(21,19), (4,-10):(22,20), (3,-11):(23,21)}
        distances[a, b] = distances[b, a] = score
        print(a + b, score, num)
    print("budget components")
    old = []
    for k in range(1, max(distances.values()) + 1):
        groups = clusters(distances, k)
        if groups != old:
            print(k, *groups)
            old = groups
    print("component count diameter paired-states")
    for g in clusters(distances, 1):
        graph = union([graphs[x] for x in g])
        assert summary(graph)[0] == sum(summary(graphs[x])[0] for x in g)
        diameter, _, p, q = distance(graph, graph, True)
        for board in (p, q):
            # The endpoints can belong to different terminal sets.
            assert any(
                z <= board and matches(board, z, late) for z in (targets[x] for x in g)
            )
        print(g, summary(graph)[0], diameter, geodesic(graph))
    return graphs


def matches(board, z, late):
    dist = bfs(board)
    d = dist[next(iter(z))]
    if {p for p, t in dist.items() if t == d} != z:
        return False
    check_board(board, z, late)
    return True


def serialize(graph):
    # Nonzero states are numbered across layers. ID 1 is the accepting sink.
    table = [[], []]
    offsets = [0]
    for layer in reversed(graph):
        base = offsets[-1]
        offsets.append(len(table) - 1)
        for row in layer[1:]:
            table.append([0 if not t else t + base for t in row])
    assert len(graph[0]) == 2
    return table


def main():
    if not __debug__:
        raise RuntimeError("run without -O")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--write", action="store_true", help="update data block inside mosaic.html"
    )
    args = ap.parse_args()
    samples = anchors()
    print("cells", len(CELLS))
    result = [describe(samples, late) for late in (False, True)]
    totals, tested = audit(CELLS, samples)
    assert totals == [[summary(a)[0] for a in group.values()] for group in result]
    assert [sum(line) for line in totals] == [802889341599744, 691976748379668480]
    print("BFS audit", tested, "island masks OK")
    data = json.dumps(
        [[serialize(a) for a in r.values()] for r in result], separators=(",", ":")
    )
    path = HERE / "mosaic.html"
    mark = '<script id="boards" type="application/json">'
    before, rest = path.read_text().split(mark)
    current, after = rest.split("</script>", 1)
    if args.write:
        path.write_text(before + mark + data + "</script>" + after)
    else:
        assert current == data


if __name__ == "__main__":
    main()
