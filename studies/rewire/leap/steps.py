"""Connect any two real boards while minimizing the largest single edit."""

from argparse import ArgumentParser
from itertools import pairwise
from pathlib import Path

from distance import HERE, Atlas, decode
from tree import path, tree
from walk import route


def edges(atlas):
    rows = []
    for line in (HERE / "edges.txt").read_text().splitlines():
        m, k, c, n, l, d, w = line.split()
        rows.append(
            (int(w), atlas.lookup[int(m), int(k), c], atlas.lookup[int(n), int(l), d])
        )
    assert rows == sorted(rows)
    return rows


def connect(atlas, source, goal, via=()):
    src, dst = atlas.identify(source), atlas.identify(goal)
    vertices = atlas.vertices
    allowed = {vertices[src].m, vertices[dst].m, *via}
    links = tree(vertices, allowed, edges(atlas))
    states = [source]
    expected = [src]

    def move(i, x):
        v = vertices[i]
        root = atlas.analysis.book.groups[v.m][v.k - 1]
        part = route(atlas.analysis, root, states[-1], x, only_single=True)
        states.extend(part[1:])
        expected.extend([i] * (len(part) - 1))

    bound = int(source != goal)
    for i, j, w in path(links, src, dst):
        d, _, x, y = atlas.pair(i, j, True)
        assert d == w and expected[-1] == i
        move(i, x)
        states.append(y)
        expected.append(j)
        bound = max(bound, d)
    move(dst, goal)
    assert all(atlas.identify(p) == i for i, p in zip(expected, states, strict=True))
    assert max(((p ^ q).bit_count() for p, q in pairwise(states)), default=0) == bound
    return states, expected, bound


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("start", type=Path)
    parser.add_argument("end", type=Path)
    parser.add_argument(
        "--via",
        type=int,
        choices=[64, 67, 68, 69],
        nargs="*",
        default=[],
        help="other score groups permitted",
    )
    args = parser.parse_args()
    atlas = Atlas()
    a, b = decode.read(args.start), decode.read(args.end)
    try:
        source, goal = decode.encode(a), decode.encode(b)
    except KeyError:
        parser.error("Outside fixed frame")
    for p in (source, goal):
        try:
            atlas.identify(p)
        except (ValueError, AssertionError, KeyError):
            parser.error("A board is invalid or outside the four families")
    states, ids, bound = connect(atlas, source, goal, args.via)
    print("batch", bound, "steps", len(states) - 1)
    for t, (p, q) in enumerate(pairwise(states), 1):
        print(
            t,
            *atlas.vertices[ids[t]].key(),
            "cost",
            (p ^ q).bit_count(),
            "close",
            sorted(decode.unpack(p & ~q)),
            "open",
            sorted(decode.unpack(q & ~p)),
        )


if __name__ == "__main__":
    main()
