"""Print one opening with a full optimal continuation, or find an opening's number."""

import argparse
from pathlib import Path

from history import Book


def rows(c):
    return [[(x, y) for y in range(-29, c) if (x - y) % 2 == 0] for x in range(1, 42)]


def draw(c, cells):
    return "\n".join(
        "".join("#" if p in cells else "." for p in row) for row in rows(c)
    )


def parse(c, data):
    raw = rows(c)
    lines = data.splitlines()
    if list(map(len, lines)) != list(map(len, raw)) or set("".join(lines)) - {"#", "."}:
        raise ValueError("Expected 41 rows in the same format as --number")
    return {p for row, line in zip(raw, lines) for p, ch in zip(row, line) if ch == "#"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("c", type=int, choices=(30, 32))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--number", type=int, default=0)
    modes.add_argument("--rank", type=Path)
    args = parser.parse_args()
    b = Book(args.c)
    if args.rank:
        try:
            print(b.rank(parse(args.c, args.rank.read_text())))
        except (KeyError, AssertionError, ValueError):
            parser.error(
                "Expected a connected board with the specified exits and marked goals"
            )
    else:
        try:
            print(draw(args.c, b.board(args.number)))
        except ValueError as e:
            parser.error(str(e))


if __name__ == "__main__":
    main()
