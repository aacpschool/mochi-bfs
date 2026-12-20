"""Compute every one of the 339,076 distances and certify the sparse graph."""

from collections import defaultdict
from itertools import combinations
from math import comb

from demo import viewer
from distance import HERE, Atlas
from marks import costs, edits, pack, part
from tree import levels, subsets, tree


def records(atlas):
    verts = atlas.vertices
    labels = tuple(sorted(atlas.goals))
    best = {}
    witnesses = defaultdict(list)
    all_edges = []
    names = [part(v) for v in verts]
    for i, j in combinations(range(len(verts)), 2):
        cost, count = atlas.pair(i, j)
        assert cost >= 2
        all_edges.append((cost, i, j))
        if names[i] == names[j]:
            continue
        key = tuple(sorted((names[i], names[j])))
        if key not in best or cost < best[key]:
            best[key] = cost
            witnesses[key].clear()
        if cost == best[key]:
            witnesses[key].append((i, j, count))
    assert len(all_edges) == comb(824, 2)
    all_edges.sort()
    retained = set()
    for group in subsets(labels):
        if len(group) <= 2:
            retained.update(tree(verts, group, all_edges))
    graph = sorted(retained)
    report = [
        f"{len(verts)} single-flip components, {len(all_edges)} distances, {len(graph)} retained edges"
    ]
    for group in subsets(labels):
        direct = tree(verts, group, all_edges)
        reduced = tree(verts, group, graph)
        assert reduced == direct
        report.append(
            "+".join(map(str, group))
            + " "
            + " ".join(f"{c}:{n}" for c, n in levels(direct).items())
        )
        if len(group) == 1:
            threshold = direct[-1][0]
            assert all(names[i] == names[j] for d, i, j in direct if d < threshold)
            assert sum(d == threshold for d, i, j in direct) == 1
    rows = ["A B distance components closest_pairs"]
    cuts = []
    for (a, b), d in sorted(best.items()):
        entries = witnesses[a, b]
        n = sum(w for i, j, w in entries)
        rows.append(f"{a} {b} {d} {len(entries)} {n}")
        if a[:2] == b[:2]:
            report.append(rows[-1])
            for i, j, w in entries:
                x, y = verts[i], verts[j]
                cuts.append(f"{x.m} {x.k} {x.tag} {y.k} {y.tag} {d} {w}")
    cert = []
    for d, i, j in graph:
        cost, n, _p, _q = atlas.pair(i, j, True)
        assert d == cost
        x, y = verts[i], verts[j]
        cert.append(f"{x.m} {x.k} {x.tag} {y.m} {y.k} {y.tag} {cost}")
    table = edits(atlas, cuts)
    mandatory = costs(atlas, table[67])
    styles = ["new pairs close open"]
    for m in sorted(table):
        for (a, b), (w, _, _) in sorted(table[m].items()):
            styles.append(f"{m} {w} {pack(a)} {pack(b)}")
    return (
        {
            "report.txt": report,
            "cuts.txt": rows,
            "contacts.txt": cuts,
            "edges.txt": cert,
            "patterns.txt": styles,
        },
        table,
        mandatory,
    )


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    atlas = Atlas()
    output, table, mandatory = records(atlas)
    for name, rows in output.items():
        p = HERE / name
        text = "\n".join(rows) + "\n"
        if args.write:
            p.write_text(text)
        else:
            assert text == p.read_text()
    viewer(atlas, table[67], mandatory, args.write)
    print("\n".join(output["report.txt"]))


if __name__ == "__main__":
    main()
