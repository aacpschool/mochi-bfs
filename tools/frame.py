"""Check a board in the slanted frame of study 086 or its relaxed variants."""
from argparse import ArgumentParser
from functools import cache
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    sys.path.insert(0, str(ROOT))
from studies.latch import shapes


@cache
def old_positions():
    # The union of the 12 x 8 old terminal sets equals the union of the 20 halves.
    halves = json.loads((ROOT / "studies/latch/examples.json").read_text())
    old = frozenset().union(*(shapes.half(side, row)[1]
                              for side, rows in enumerate(halves) for row in rows))
    if len(old) != 143:
        raise ValueError("Incorrect size of the reference union U")
    return old


def score(rows, *, free_l20=False, free_l18=False):
    try:
        points = shapes.unpack(rows)
    except AssertionError:
        raise ValueError("Expected 29 rows of # and . with lengths 20, 19, 20, ..., 20") from None
    try:
        distances = shapes.bfs(points)
    except AssertionError:
        raise ValueError("Check the entrance and connectivity to the origin") from None

    def layer(d):
        return {p for p, v in distances.items() if v == d}

    early = {(i, 0) for i in range(2, 16, 2)} | {(16, -2), (14, 2)}
    if any(distances.get(p, 38) >= 18 for p in early):
        raise ValueError("Nine required trunk cells must be reached before distance 18")
    if max(distances.values()) != 37:
        raise ValueError("The maximum distance must be 37")
    if free_l18:
        return {"F": len(layer(37)), "L18": sorted(layer(18)), "L20": sorted(layer(20))}
    if layer(18) != {(16, -4), (14, 4)}:
        raise ValueError("Incorrect layer at distance 18")
    required = {(16, -6), (14, 6)}
    if not free_l20 and not required <= layer(20):
        raise ValueError("Missing a required branch at distance 20")
    if free_l20:
        return {"F": len(layer(37)), "L20": sorted(layer(20)),
                "missing": sorted(required - layer(20))}

    old = old_positions()
    added = layer(20) - required
    blocked = {(i + a, j + b) for i, j in added for a in (-1, 1) for b in (-1, 1)} & old
    last = layer(37)
    kept = len(last & old)
    return {"F": len(last), "old": kept, "M": len(last - old), "e": 131 - len(blocked) - kept,
            "|D_A|": len(blocked), "A": sorted(added), "new": sorted(last - old)}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path, help="same diagonal format as studies/plume/six0.txt")
    parser.add_argument("--free-l20", action="store_true",
                        help="allow any layer at distance 20 and report the two original roots")
    parser.add_argument("--free-l18", action="store_true",
                        help="allow any layers at distances 18 and 20, retaining the nine early cells")
    args = parser.parse_args()
    try:
        result = score(args.board.read_text().splitlines(), free_l20=args.free_l20,
                       free_l18=args.free_l18)
    except (OSError, ValueError) as e:
        parser.error(str(e))
    for key, value in result.items():
        print(f"{key} = {value}")
