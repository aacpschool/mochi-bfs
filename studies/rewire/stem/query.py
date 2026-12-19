"""Evaluate all scores on one real board. The four full-board scores use distances to sets."""

from argparse import ArgumentParser
from pathlib import Path

from scale import ANCHORS, CELLS, SIDES, Atlas, Score, decode, index, scores


def distances_to_sides(atlas, p):
    # Hamming distance to p = |p| - number of common openings
    # + number of openings outside p.
    all_cells = (1 << len(CELLS)) - 1
    values = Score("-", all_cells ^ p, p).bounds(atlas)
    return {k: p.bit_count() + values[k][0] for k in SIDES}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    atlas = Atlas()
    try:
        p = decode.encode(decode.read(args.path))
        group = index(atlas)(p)
    except (KeyError, ValueError, AssertionError):
        parser.error("Expected a legal board from the eight sides of leap")
    print(group)
    d = distances_to_sides(atlas, p)
    assert d[group] == 0
    print("distances", *d.items())
    print("full", *(min(d[x] + c, d[y]) for x, c, y in ANCHORS))
    print("local", *(f"{i}={s.value(p)}" for i, s in enumerate(scores(), 1)))


if __name__ == "__main__":
    main()
