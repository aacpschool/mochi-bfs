"""Connect two 67-new 33-old boards. The largest step is optimal across sides."""

from argparse import ArgumentParser
from itertools import pairwise
from pathlib import Path

from pool import HERE, category

# isort: split
from distance import Atlas, decode
from model import bfs, frame
from steps import connect


def routes():
    for line in (HERE / "routes.txt").read_text().splitlines():
        a, b, n, *examples = line.split()
        assert len(examples) == 4
        yield a, b, int(n), [frame.unpack(row) for row in examples]


def status(mask):
    try:
        return category()[frozenset(bfs(decode.unpack(mask))[37])]
    except (AssertionError, KeyError):
        raise ValueError("Invalid board or score") from None


def walk(atlas, x, y, allow=2, drop=False):
    ro, ko = status(x)
    rt, kt = status(y)
    if ko != "33" or kt != "33":
        raise ValueError("Need 67 new and 33 old at both endpoints")
    if ro == rt or not allow:
        return connect(atlas, x, y)[0]
    if ro == 35:
        return walk(atlas, y, x, allow, drop)[::-1]
    a, b = ("32" if allow == 2 else "33"), ("D" if drop else "32")
    path = next(path for u, v, n, path in routes() if (u, v, n) == (a, b, 1))
    p, i, j, q = map(decode.encode, path)
    states = connect(atlas, x, p)[0]
    for t in (i, j, q):
        if t != states[-1]:
            states.append(t)
    states.extend(connect(atlas, q, y)[0][1:])
    return states


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("start", type=Path)
    p.add_argument("end", type=Path)
    p.add_argument(
        "--allow",
        choices=[0, 1, 2],
        type=int,
        default=2,
        help="maximum visits to boards with only 32 old targets",
    )
    p.add_argument(
        "--drop",
        action="store_true",
        help="require all last layers to be subsets of full ones",
    )
    args = p.parse_args()
    atlas = Atlas()
    try:
        x, y = (decode.encode(decode.read(path)) for path in [args.start, args.end])
        states = walk(atlas, x, y, args.allow, args.drop)
    except (ValueError, KeyError) as e:
        p.error(str(e))
    largest = max(((x ^ y).bit_count() for x, y in pairwise(states)), default=0)
    print("batch", largest, "steps", len(states) - 1)
    for k, (x, y) in enumerate(pairwise(states), 1):
        turn, group = status(y)
        print(
            k,
            "turn",
            turn,
            "group",
            group,
            "cost",
            (x ^ y).bit_count(),
            "close",
            sorted(decode.unpack(x & ~y)),
            "open",
            sorted(decode.unpack(y & ~x)),
        )


if __name__ == "__main__":
    main()
