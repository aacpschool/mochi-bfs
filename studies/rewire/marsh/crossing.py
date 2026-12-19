"""Walk between any two 67+33 boards while retaining at least 31 old positions."""

from argparse import ArgumentParser
from itertools import pairwise
from pathlib import Path

from reservoir import encode

# isort: split
from decode import unpack
from model import bfs, frame
from moves import data, value, walk
from walk67 import Atlas, connect, decode, status


def bridge(number, example):
    a, b = data()["ends"]
    rows = [(p, q) for tag, k, i, j, p, q in walk() if tag == "24" and k == number]
    p, q = rows[example - 1]

    def attach(x, options):
        return min(map(value, options), key=lambda y: (x ^ y).bit_count())

    return attach(p, a), p, q, attach(q, b)


def connect_full(atlas, x, y, number=1, example=1):
    ro, ko = status(x)
    rt, kt = status(y)
    if ko != "33" or kt != "33":
        raise ValueError("Expected two 67+33 boards")
    if ro == rt:
        return connect(atlas, x, y)[0]
    link = bridge(number, example)
    if ro == 31:
        link = link[::-1]
    first, p, q, last = link
    return connect(atlas, x, first)[0] + [p, q] + connect(atlas, last, y)[0]


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("start", type=Path)
    p.add_argument("end", type=Path)
    p.add_argument(
        "--edit", type=int, default=1, metavar="1..144", choices=range(1, 145)
    )
    p.add_argument("--pair", type=int, default=1, choices=range(1, 9))
    args = p.parse_args()
    try:
        x, y = (encode(decode.read(path)) for path in (args.start, args.end))
        states = connect_full(Atlas(), x, y, args.edit, args.pair)
    except (KeyError, ValueError) as e:
        p.error(str(e))
    largest = max(((x ^ y).bit_count() for x, y in pairwise(states)), default=0)
    assert states[0] == x and states[-1] == y and largest <= 52
    print("batch", largest, "steps", len(states) - 1)
    for step, (a, b) in enumerate(pairwise(states), 1):
        z = bfs(unpack(b))[37]
        assert len(z - frame.old_sites()) == 67 and len(z) >= 98
        print(
            step,
            "old",
            len(z) - 67,
            "cost",
            (a ^ b).bit_count(),
            "close",
            sorted(unpack(a & ~b)),
            "open",
            sorted(unpack(b & ~a)),
        )


if __name__ == "__main__":
    main()
