"""Export or look up any indexed board in the offline atlas."""

import argparse
import json
from pathlib import Path

from circuit import CounterTable
from grid import HERE, decode, encode, frame, ports


def pack(items, nodes, roots, small, large):
    banks = {}
    reference = {}
    changes = None

    def points(z):
        return sorted(map(encode, z))

    for case in items:
        c, name, moved, d = key = case.key()
        base = reference.setdefault(c, case.goals)
        t = (c, name, d)
        banks.setdefault(t, [None, None, None])
        row = banks[t]
        row[moved] = roots[key]
        if not moved:
            row[2] = points(base ^ case.goals)
        else:
            delta = sorted(set(row[2]) ^ set(points(base ^ case.goals)))
            if changes is None:
                changes = delta
            assert changes == delta and len(changes) == 8
    return {
        "nodes": nodes,
        "rows": [[*k, *v] for k, v in sorted(banks.items())],
        "base": {str(c): points(z) for c, z in reference.items()},
        "moved": changes,
        "mirror": points(small),
        "patch": points(large),
    }


def serialize(book):
    return json.dumps(book, separators=(",", ":"))


def payload():
    src = (HERE / "nectar.html").read_text()
    return src.split("const BOOK=")[1].split(";\n")[0]


class Atlas:
    def __init__(self, data):
        self.table = CounterTable(data["nodes"])
        self.mirror = set(map(decode, data["mirror"]))
        self.patch = set(map(decode, data["patch"]))
        self.roots = {}
        self.targets = {}
        self.reverse = {}
        change = set(map(decode, data["moved"]))
        for c, name, d, a, b, delta in data["rows"]:
            original = set(map(decode, data["base"][str(c)])) ^ set(map(decode, delta))
            for moved, r, z in ((0, a, original), (1, b, original ^ change)):
                key = c, name, moved, d
                assert key not in self.roots
                self.roots[key] = r
                self.targets[key] = frozenset(z)
                assert (5, -3) in z
                assert self.reverse.setdefault((c, d, frozenset(z)), key) == key

    def check(self, key, cells):
        c, _, _, d = key
        dist = frame(c).walk(cells)
        assert {q for q, t in dist.items() if t == d} == self.targets[key]
        assert {q for q, t in dist.items() if t == d - 17} == ports(c)
        return dist

    def sample(self, key, h, n):
        r = self.roots[key]
        if h < 0 or h > 4 or not 0 <= n < self.table.exact(r, h):
            raise ValueError("No board at that height and rank")
        return self.table.select(r, h, n)

    def locate(self, c, cells):
        times = frame(c).walk(cells)
        d = times[5, -3]
        z = frozenset(q for q, t in times.items() if t == d)
        key = self.reverse[c, d, z]
        found = self.table.locate(self.roots[key], cells)
        if not found:
            raise ValueError("The board does not occur in this atlas")
        h, k = found
        assert h == max(times.values()) - d
        return key, h, k

    def reflect(self, cells):
        return (cells - self.mirror) | {(x, -30 - y) for x, y in cells & self.mirror}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("c", type=int, choices=[30, 32])
    p.add_argument(
        "name", nargs="?", help="switch word, with a trailing + for the exchange"
    )
    p.add_argument("d", nargs="?", type=int)
    p.add_argument("--extra", type=int, default=0, help="actual last step minus d")
    p.add_argument("--number", type=int, default=0)
    p.add_argument("--counts", action="store_true")
    p.add_argument("--locate", type=Path)
    args = p.parse_args()
    atlas = Atlas(json.loads(payload()))
    c = args.c
    g = frame(c)
    if args.locate:
        try:
            key, h, k = atlas.locate(c, g.parse(args.locate.read_text()))
        except (ValueError, KeyError, AssertionError):
            p.error("Expected an indexed, connected board")
        _, word, moved, d = key
        print(c, word + "+" * moved, d, "--extra", h, "--number", k)
        return
    if args.name is None or args.d is None:
        p.error("Both switch word and scoring step are required")
    key = c, args.name.removesuffix("+"), int(args.name.endswith("+")), args.d
    if key not in atlas.roots:
        p.error("Unknown frame, switch word or scoring step")
    if args.counts:
        for i, n in enumerate(atlas.table.heights(atlas.roots[key])):
            print(i, n)
        return
    try:
        cells = atlas.sample(key, args.extra, args.number)
    except ValueError as e:
        p.error(str(e))
    dist = atlas.check(key, cells)
    assert max(dist.values()) == args.d + args.extra
    print(g.draw(cells))


if __name__ == "__main__":
    main()
