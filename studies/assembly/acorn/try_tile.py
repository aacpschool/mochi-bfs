"""Print a template example or score a proposed tile without assuming it is optimal."""

from argparse import ArgumentParser
from pathlib import Path

from tree import ORIGIN, START, Pack, bfs, positions, slots


def score(c, lines, templates):
    rows = positions(42, 30, c)
    if list(map(len, lines)) != list(map(len, rows)) or set("".join(lines)) - {
        "#",
        ".",
    }:
        raise ValueError("Expected 41 rows of #/. in the same shape as the example")
    points = {
        p for row, line in zip(rows, lines) for p, ch in zip(row, line) if ch == "#"
    }
    if {p for p in points if p[0] <= 2 and p[1] <= 2} != START:
        raise ValueError(
            "The two entry cells are required and must be isolated from other entrances"
        )
    dist = bfs(points | {ORIGIN}, ORIGIN)
    for (width, d), v in templates.items():
        if width == c:
            n = sum(t == d for t in dist.values())
            if n:
                yield d, n, v.ratio(n)


def example(c, d):
    v = next(
        v
        for v in Pack().nodes
        if not v.arms
        and (v.w, v.b, v.c, v.z, v.d, v.base)
        == (42, 30, c, 0, d, 272 if c == 30 else 281)
    )
    return [
        "".join("#" if p in v.dist else "." for p in row)
        for row in positions(42, 30, c)
    ]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("c", type=int, choices=(30, 32))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--time",
        type=int,
        choices=(53, 55),
        default=55,
        help="Choose the 281-goal example (C=32)",
    )
    mode.add_argument("--try", type=Path, dest="candidate")
    args = parser.parse_args()
    if not args.candidate:
        if args.c == 30 and args.time != 55:
            parser.error("The C=30 example has D=55")
        print(*example(args.c, args.time), sep="\n")
    else:
        results = list(score(args.c, args.candidate.read_text().splitlines(), slots()))
        if not results:
            print("No occupied layer in the requested range")
        for d, n, ratio in results:
            print("D", d, "F", n, "ratio", ratio, "above 20.4%", 250 * ratio > 51)


if __name__ == "__main__":
    main()
