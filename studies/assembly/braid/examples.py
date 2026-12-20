"""Unrank an optimal recipe, expand the entire board and verify it by BFS."""

from argparse import ArgumentParser
from collections import defaultdict
import json
import lzma

from geometry import ROOT, draw, library, rectangle
from recipes import unpack

# Use zero-based ranks internally. The page and command line start at one.
MINIMAL = 1151955507966642462653356690683
LARGE = 109099374169921796867218787
RARE = 16358415859307455719694820352
TOTAL = 20316028523272739611130776780800
FINAL = 1431119934432853206689044758528
BOARDS = 16385075561082442393688951586816


def saved():
    nodes, roots = json.loads((ROOT / "graph.json").read_text())
    return nodes, roots


def frequencies():
    data = {}
    table = lzma.decompress((ROOT / "frequency.txt.xz").read_bytes()).decode("ascii")
    for line in table.splitlines():
        x, y, v = map(int, line.split())
        assert (x, y) not in data and 0 < v <= FINAL
        data[x, y] = v
    assert sum(data.values()) == 4063 * FINAL
    return data


def demo_data():
    nodes, roots = saved()
    seeds, _ = library()
    needed = {op[0] for _, ops in nodes for op in ops if len(op) == 1}
    dist = defaultdict(list)
    for (x, y), v in frequencies().items():
        dist[str(v)].append(x * 256 + y + 128)
    return dict(
        nodes=nodes,
        roots=roots,
        leaves={str(i): seeds[i] for i in sorted(needed)},
        base=[(ROOT / (p + ".txt")).read_text().splitlines() for p in ("same", "old")],
        freq=dist,
        different=str(FINAL),
        rank=[str(i) for i in (MINIMAL, LARGE, RARE)],
        size=str(TOTAL),
    )


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("number", nargs="?", type=int, default=MINIMAL + 1, help="one-based rank")
    ap.add_argument(
        "--board", action="store_true", help="output Cartesian grid with S as origin"
    )
    args = ap.parse_args()
    if not 1 <= args.number <= TOTAL:
        ap.error(f"rank must lie between 1 and {TOTAL}")
    data = unpack(saved(), library()[0], args.number - 1)
    sig, points, info = draw(data)
    assert sig[:5] == (166, 116, 122, 255, 4063)
    if args.board:
        print(rectangle(points), end="")
    else:
        print(*data, sep="\n")


if __name__ == "__main__":
    main()
