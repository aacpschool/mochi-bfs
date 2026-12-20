"""Extract a fixed-frame board by size and serial number. --locate inverts it."""

import json
from argparse import ArgumentParser
from collections import Counter
from functools import cache
from pathlib import Path

from family import Decoder
from model import CAPS, CELLS, HERE, INDEX, bfs, frame, last_layers

PREFIX = "const book = "


def encode(board):
    return sum(1 << INDEX[v] for v in board)


def unpack(number):
    return {p for i, p in enumerate(CELLS) if number >> i & 1}


class Book:
    def __init__(self, nodes=None, groups=None):
        if nodes is None:
            (line,) = [
                row
                for row in (HERE / "ember.html").read_text().splitlines()
                if row.startswith(PREFIX)
            ]
            data = json.loads(line[len(PREFIX) : -1])
            self.window = data["window"]
            nodes = data["nodes"]
            groups = {int(m): seq for m, seq in data["roots"].items()}
        self.decoder = Decoder(nodes)
        self.groups = groups
        self.sizes = cache(self._sizes)

    def entries(self, m, layer=0):
        seq = self.groups[m]
        if layer == 0:
            return enumerate(seq, 1)
        if not 1 <= layer <= len(seq):
            raise ValueError(f"Layer must be in 1..{len(seq)}")
        return [(layer, seq[layer - 1])]

    def _sizes(self, m, layer=0):
        count = Counter()
        for _, node in self.entries(m, layer):
            count.update(self.decoder.at(node))
        return {n + 1: count[n] for n in sorted(count)}

    def select(self, m, layer=0, size=None, number=1):
        sizes = self.sizes(m, layer)
        if size is None:
            size = min(sizes)
        if size not in sizes:
            raise ValueError(f"No board of size {size}, try {min(sizes)}..{max(sizes)}")
        if not 1 <= number <= sizes[size]:
            raise ValueError(f"Number must be in 1..{sizes[size]}")
        rank = number - 1
        for k, node in self.entries(m, layer):
            count = self.decoder.at(node).get(size - 1, 0)
            if rank < count:
                board = unpack(self.decoder.select(node, size - 1, rank))
                assert len(board) + 1 == size
                return k, board
            rank -= count
        raise AssertionError("Missing board")

    def locate(self, board, m, layer):
        node = self.groups[m][layer - 1]
        rank = self.decoder.rank(node, encode(board))
        if rank is None:
            raise ValueError("Board outside family")
        prior = sum(self.sizes(m, i).get(1 + len(board), 0) for i in range(1, layer))
        return 1 + rank + prior, 1 + rank


def read(path):
    lines = path.read_text().splitlines()
    if list(map(len, lines)) != list(map(len, frame.ROWS)) or set("".join(lines)) - {
        "#",
        ".",
    }:
        raise ValueError("Expected 29 rows of # and .")
    return {
        v for line, row in zip(lines, frame.ROWS) for v, s in zip(row, line) if s == "#"
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("new", type=int, nargs="?", choices=sorted(CAPS))
    parser.add_argument(
        "layer", type=int, nargs="?", default=0, help="bloom layer, default is all layers"
    )
    parser.add_argument("--size", type=int, help="including origin, default smallest")
    parser.add_argument(
        "--number", type=int, default=1, help="1-based within selection"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--locate", type=Path, help="print both serial numbers of a board"
    )
    mode.add_argument(
        "--swap", type=Path, help="emit a nearest board at the other end of 68/69"
    )
    args = parser.parse_args()
    book = Book()
    try:
        if args.locate or args.swap:
            board = read(args.locate or args.swap)
            try:
                last = bfs(board)[37]
            except AssertionError:
                raise ValueError("Invalid fixed-frame board") from None
            m = len(last - frame.old_sites())
            if CAPS.get(m) != len(last & frame.old_sites()):
                raise ValueError("Board outside the four families")
            goals = last_layers()
            k = goals[m].index(last) + 1
            if args.swap:
                from window import swapped

                if m not in (68, 69):
                    raise ValueError("Use a board with 68 or 69 new goals")
                other = unpack(swapped(board, m, book.window))
                assert bfs(other)[37] == goals[137 - m][k - 1]
                print(frame.diagram(other), end="")
                return
            all_num, sub_num = book.locate(board, m, k)
            print(f"{m} --size {len(board) + 1} --number {all_num}")
            print(f"{m} {k} --size {len(board) + 1} --number {sub_num}")
        else:
            if args.new is None:
                parser.error("Specify a new count, or use --locate")
            k, p = book.select(args.new, args.layer, args.size, args.number)
            assert bfs(p)[37] == last_layers()[args.new][k - 1]
            print(frame.diagram(p), end="")
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
